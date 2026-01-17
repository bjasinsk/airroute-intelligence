import math
from typing import List

from fastapi import APIRouter, HTTPException, Query
from neo4j import GraphDatabase

from tass.app.backend.queries.airport_queries import get_all_airports_query
from tass.app.backend.queries.flight_queries import (
    calculate_wjp_score,
    get_direct_flights_query,
    get_one_stopover_flights_query,
    normalize_weights,
)
from tass.config import (
    NEO4J_DATABASE,
    NEO4J_PASSWORD,
    NEO4J_URI,
    NEO4J_USERNAME,
)

router = APIRouter()


@router.get("/search-flights/")
def search_flights(
    start_airport: str,
    end_airport: str = Query(default=None),
    days: List[int] = Query(default=[1, 2, 3, 4, 5, 6, 7]),
    max_price: float = Query(default=None),
    max_stops: int = Query(default=2),
    min_score: float = Query(default=0.0),
    max_duration: int = Query(default=None),
    w_price: float = Query(default=0.5),
    w_comfort: float = Query(default=0.5),
    w_wifi: float = Query(default=0.2),
    w_service: float = Query(default=0.2),
    sort_by: str = Query(default="wjp"),
    reverse: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
):
    if page < 1:
        raise HTTPException(status_code=400, detail="Page must be >= 1")
    if page_size < 1 or page_size > 100:
        raise HTTPException(status_code=400, detail="Page size must be between 1 and 100")

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        path_limit = max_stops + 1

        total_w = w_comfort + w_wifi + w_service + w_price
        if total_w > 0:
            w_comfort_norm = w_comfort / total_w
            w_wifi_norm = w_wifi / total_w
            w_service_norm = w_service / total_w
            w_price_norm = w_price / total_w
        else:
            w_comfort_norm = w_wifi_norm = w_service_norm = w_price_norm = 0.25

        # Build optimized query using indexes on Airport.iata
        if end_airport:
            match_clause = f"""
            MATCH (a:Airport {{iata: $start_iata}})
            WHERE a.iata IS NOT NULL

            MATCH path = (a)-[:FLIGHTS*1..{path_limit}]->(b:Airport {{iata: $end_iata}})
            WHERE b.iata IS NOT NULL

            WITH path
            """
        else:
            match_clause = f"""
            MATCH (a:Airport {{iata: $start_iata}})
            WHERE a.iata IS NOT NULL

            MATCH path = (a)-[:FLIGHTS*1..{path_limit}]->(b:Airport)
            WHERE b.latitude IS NOT NULL
              AND b.longitude IS NOT NULL

            WITH path
            """

        count_query = f"""
        {match_clause}

        WHERE all(f IN relationships(path)
                  WHERE any(day IN $selected_days WHERE day IN f.days))
          AND all(f IN relationships(path)
                  WHERE f.score >= $min_score OR f.score IS NULL)
          AND ($max_price IS NULL
               OR reduce(s = 0, f IN relationships(path) | s + f.price) <= $max_price)
          AND ($max_duration IS NULL
               OR reduce(d = 0, f IN relationships(path) | d + f.duration) <= $max_duration)

        RETURN COUNT(path) AS total_count
        """

        query_params = {
            "start_iata": start_airport.upper(),
            "selected_days": days,
            "max_price": max_price,
            "min_score": min_score,
            "max_duration": max_duration,
            "w_comfort": w_comfort_norm,
            "w_wifi": w_wifi_norm,
            "w_service": w_service_norm,
            "w_price": w_price_norm,
        }

        if end_airport:
            query_params["end_iata"] = end_airport.upper()

        count_records, _, _ = driver.execute_query(
            count_query,
            **query_params,
            database_=NEO4J_DATABASE,
        )

        total_count = count_records[0]["total_count"] if count_records else 0

        # Pagination - 2. count pagination metadata
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1
        if page > total_pages:
            page = total_pages

        skip = (page - 1) * page_size
        has_next = page < total_pages
        has_previous = page > 1

        wjp_calculation = """
        WITH path,
             relationships(path) AS rels,
             reduce(s = 0, f IN relationships(path) | s + f.price) AS total_price,
             reduce(d = 0, f IN relationships(path) | d + f.duration) AS total_duration,
             size(relationships(path)) - 1 AS stopovers

        UNWIND rels AS rel
        OPTIONAL MATCH (airline:Airline {icao: rel.airline_icao})
        WHERE airline.icao IS NOT NULL

        WITH path, total_price, total_duration, stopovers,
             collect({
                airline: rel.airline_icao,
                price: rel.price,
                duration: rel.duration,
                flight_score: coalesce(rel.score, 2.5),
                reviews: coalesce(rel.reviews_count, 0),
                wifi: coalesce(toInteger(airline.wifi_connectivity), 0),
                comfort: coalesce(toInteger(airline.seat_comfort), 0),
                service: coalesce(toInteger(airline.staff_service), 0),
                food: coalesce(toInteger(airline.food_beverages), 0),
                entertainment: coalesce(toInteger(airline.inflight_entertainment), 0),
                recommended: coalesce(toInteger(airline.recommended), 0)
             }) AS segments

        WITH path, total_price, total_duration, stopovers, segments,
             reduce(total_q = 0.0, seg IN segments |
                total_q + (
                    (coalesce(seg.comfort, 2.5) * $w_comfort +
                     coalesce(seg.wifi, 2.5) * $w_wifi +
                     coalesce(seg.service, 2.5) * $w_service +
                     (coalesce(seg.recommended, 50) / 20.0) * 0.1) *
                    CASE WHEN coalesce(seg.reviews, 0) < 10 THEN 0.8 ELSE 1.0 END
                )
             ) AS total_quality_points

        WITH path, total_price, total_duration, stopovers, segments,
             total_quality_points / size(segments) AS avg_q,
             CASE
                WHEN $max_price IS NOT NULL AND $max_price > 0
                THEN 5.0 * (1.0 - (total_price / toFloat($max_price)))
                ELSE 2.5
             END AS price_score

        WITH path, total_price, total_duration, stopovers, segments,
             ((avg_q + (price_score * $w_price)) - (stopovers * 0.1)) AS wjp
        """

        # sorting enstablished in UI
        sort_clause = ""
        if sort_by == "wjp":
            sort_clause = "ORDER BY wjp DESC"
        elif sort_by == "price":
            sort_clause = f"ORDER BY total_price {'DESC' if reverse else 'ASC'}"
        elif sort_by == "duration":
            sort_clause = f"ORDER BY total_duration {'DESC' if reverse else 'ASC'}"

        query = f"""
        {match_clause}

        WHERE all(f IN relationships(path)
                  WHERE any(day IN $selected_days WHERE day IN f.days))
          AND all(f IN relationships(path)
                  WHERE f.score >= $min_score OR f.score IS NULL)
          AND ($max_price IS NULL
               OR reduce(s = 0, f IN relationships(path) | s + f.price) <= $max_price)
          AND ($max_duration IS NULL
               OR reduce(d = 0, f IN relationships(path) | d + f.duration) <= $max_duration)

        {wjp_calculation}

        RETURN
            [n IN nodes(path) | n.iata] AS route,
            stopovers,
            total_price,
            total_duration,
            segments,
            round(wjp * 100) / 100.0 AS wjp

        {sort_clause}
        SKIP $skip LIMIT $limit
        """

        query_params["skip"] = skip
        query_params["limit"] = page_size

        records, _, _ = driver.execute_query(
            query,
            **query_params,
            database_=NEO4J_DATABASE,
        )

        results = [record.data() for record in records]

    return {
        "results": results,
        "pagination": {
            "current_page": page,
            "page_size": page_size,
            "total_count": total_count,
            "total_pages": total_pages,
            "has_next": has_next,
            "has_previous": has_previous,
        },
    }


@router.get("/airports/")
def get_airports():
    """
    Get all airports with coordinates and outgoing flight counts.

    Returns:
        List of airports with metadata including coordinates and flight counts
    """
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        query = get_all_airports_query()

        records, _, _ = driver.execute_query(
            query,
            database_=NEO4J_DATABASE,
        )

        airports = []
        for record in records:
            data = record.data()
            airports.append(
                {
                    "iata": data["iata"],
                    "name": data["name"],
                    "city": data["city"],
                    "country": data["country"],
                    "latitude": data["latitude"],
                    "longitude": data["longitude"],
                    "outgoing_flights_count": data["outgoing_flights_count"],
                }
            )

    return {"airports": airports}


@router.get("/airports/{iata}/top-flights/")
def get_top_flights(
    iata: str,
    limit: int = Query(default=5, ge=1, le=20),
    sort_by: str = Query(default="price", pattern="^(price|duration|wjp|reviews)$"),
    w_price: float = Query(default=0.5),
    w_comfort: float = Query(default=0.5),
    w_wifi: float = Query(default=0.2),
    w_service: float = Query(default=0.2),
    max_stops: int = Query(default=1, ge=0, le=1),
):
    """
    Get top N recommended flights from a specific airport.

    Args:
        iata: Airport IATA code
        limit: Number of recommendations to return (1-20)
        sort_by: Sort criterion - "price" (default), "duration", "wjp", or "reviews"
        w_price: Weight for price (default 0.5)
        w_comfort: Weight for comfort (default 0.5)
        w_wifi: Weight for wifi (default 0.2)
        w_service: Weight for service (default 0.2)
        max_stops: Maximum stopovers (0 or 1, default 1)

    Returns:
        Top flight recommendations sorted by chosen criterion
    """
    origin_iata = iata.upper()

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        # Verify airport exists using indexed property
        verify_query = """
        MATCH (a:Airport {iata: $iata})
        WHERE a.iata IS NOT NULL
        RETURN a.iata as iata
        """
        verify_records, _, _ = driver.execute_query(
            verify_query,
            iata=origin_iata,
            database_=NEO4J_DATABASE,
        )

        if not verify_records:
            raise HTTPException(status_code=404, detail=f"Airport {origin_iata} not found")

        # Normalize weights
        w_comfort_norm, w_wifi_norm, w_service_norm, w_price_norm, _ = normalize_weights(
            w_price, w_comfort, w_wifi, w_service
        )

        recommendations = []

        # Get direct flights
        direct_query = get_direct_flights_query()
        direct_records, _, _ = driver.execute_query(
            direct_query,
            origin_iata=origin_iata,
            database_=NEO4J_DATABASE,
        )

        for record in direct_records:
            data = record.data()
            segment = {
                "airline": data["airline"],
                "price": data["price"],
                "duration": data["duration"],
                "reviews": data["reviews_count"],
                "comfort": data["comfort"],
                "wifi": data["wifi"],
                "service": data["service"],
                "food": data["food"],
                "entertainment": data["entertainment"],
                "recommended": data["recommended"],
            }

            wjp_score = calculate_wjp_score(
                segments=[segment],
                total_price=data["price"],
                stopovers=0,
                w_comfort=w_comfort_norm,
                w_wifi=w_wifi_norm,
                w_service=w_service_norm,
                w_price=w_price_norm,
                max_price=None,
            )

            recommendations.append(
                {
                    "destination_iata": data["destination_iata"],
                    "destination_name": data["destination_name"],
                    "destination_city": data["destination_city"],
                    "destination_country": data["destination_country"],
                    "route": data["route"],
                    "airline": data["airline"],
                    "price": data["price"],
                    "duration": data["duration"],
                    "wjp_score": round(wjp_score, 2),
                    "stopovers": 0,
                    "comfort": data["comfort"],
                    "wifi": data["wifi"],
                    "service": data["service"],
                    "reviews_count": data["reviews_count"],
                }
            )

        # Get 1-stopover flights if allowed
        if max_stops >= 1:
            stopover_query = get_one_stopover_flights_query()
            stopover_records, _, _ = driver.execute_query(
                stopover_query,
                origin_iata=origin_iata,
                database_=NEO4J_DATABASE,
            )

            for record in stopover_records:
                data = record.data()

                # Calculate average ratings across segments
                segments = data["segments"]
                avg_comfort = sum(s["comfort"] for s in segments) / len(segments)
                avg_wifi = sum(s["wifi"] for s in segments) / len(segments)
                avg_service = sum(s["service"] for s in segments) / len(segments)
                avg_reviews = sum(s["reviews"] for s in segments) / len(segments)

                wjp_score = calculate_wjp_score(
                    segments=segments,
                    total_price=data["price"],
                    stopovers=1,
                    w_comfort=w_comfort_norm,
                    w_wifi=w_wifi_norm,
                    w_service=w_service_norm,
                    w_price=w_price_norm,
                    max_price=None,
                )

                # Use first segment's airline as representative
                first_segment = segments[0]

                recommendations.append(
                    {
                        "destination_iata": data["destination_iata"],
                        "destination_name": data["destination_name"],
                        "destination_city": data["destination_city"],
                        "destination_country": data["destination_country"],
                        "route": data["route"],
                        "airline": first_segment["airline"],
                        "price": data["price"],
                        "duration": data["duration"],
                        "wjp_score": round(wjp_score, 2),
                        "stopovers": 1,
                        "comfort": round(avg_comfort, 1),
                        "wifi": round(avg_wifi, 1),
                        "service": round(avg_service, 1),
                        "reviews_count": int(avg_reviews),
                    }
                )

        # Sort by chosen criterion
        if sort_by == "price":
            recommendations.sort(key=lambda x: x["price"])  # ascending (cheapest first)
        elif sort_by == "duration":
            recommendations.sort(key=lambda x: x["duration"])  # ascending (shortest first)
        elif sort_by == "wjp":
            recommendations.sort(key=lambda x: x["wjp_score"], reverse=True)  # descending (best first)
        elif sort_by == "reviews":
            recommendations.sort(key=lambda x: x["reviews_count"], reverse=True)  # descending (most reviewed first)

        top_recommendations = recommendations[:limit]

    return {
        "origin_airport": origin_iata,
        "recommendations": top_recommendations,
    }
