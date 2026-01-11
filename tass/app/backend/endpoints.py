from typing import List

from fastapi import APIRouter, Query
from neo4j import GraphDatabase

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
    end_airport: str,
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
):
    print(">>> ENTERED search_flights <<<")
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        path_limit = max_stops + 1

        # Zmień tę linię (i wszystkie inne, gdzie używasz {} wewnątrz f-stringa)
        query = f"""
        MATCH path = (a:Airport {{iata: $start_iata}})
                   -[:FLIGHTS*1..{path_limit}]->
                   (b:Airport {{iata: $end_iata}})

        WHERE all(f IN relationships(path)
                  WHERE any(day IN $selected_days WHERE day IN f.days))
          AND all(f IN relationships(path)
                  WHERE f.score >= $min_score OR f.score IS NULL)
          AND ($max_price IS NULL
               OR reduce(s = 0, f IN relationships(path) | s + f.price) <= $max_price)
          AND ($max_duration IS NULL
               OR reduce(d = 0, f IN relationships(path) | d + f.duration) <= $max_duration)

        WITH path, relationships(path) AS rels
        UNWIND rels AS rel
        
        OPTIONAL MATCH (airline:Airline {{icao: rel.airline_icao}})

        WITH path,
             collect({{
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
             }}) AS segments

        RETURN
            [n IN nodes(path) | n.iata] AS route,
            size(relationships(path)) - 1 AS stopovers,
            reduce(s = 0, f IN relationships(path) | s + f.price) AS total_price,
            reduce(d = 0, f IN relationships(path) | d + f.duration) AS total_duration,
            segments
        """

        # 🔍 DEBUG – zobacz dokładnie, co idzie do Neo4j
        print("\n===== CYPHER QUERY SENT TO NEO4J =====")
        print(query)
        print("=====================================\n")

        records, _, _ = driver.execute_query(
            query,
            start_iata=start_airport.upper(),
            end_iata=end_airport.upper(),
            selected_days=days,
            max_price=max_price,
            min_score=min_score,
            max_duration=max_duration,
            database_=NEO4J_DATABASE,
        )

        results = []
        total_w = w_comfort + w_wifi + w_service + w_price

        if total_w > 0:
            w_comfort = w_comfort / total_w
            w_wifi = w_wifi / total_w
            w_service = w_service / total_w
            w_price = w_price / total_w
        else:
            total_w = 1
            w_comfort = w_wifi = w_service = w_price = 0.25

        for record in records:
            data = record.data()
            if not data.get("segments"):
                continue

            total_quality_points = 0.0
            for seg in data["segments"]:
                s_wifi = seg.get("wifi") or 2.5
                s_comfort = seg.get("comfort") or 2.5
                s_service = seg.get("service") or 2.5
                s_rec = (seg.get("recommended") or 50) / 20.0

                q = s_comfort * w_comfort + s_wifi * w_wifi + s_service * w_service + s_rec * 0.1

                if seg.get("reviews", 0) < 10:
                    q *= 0.8
                total_quality_points += q

            avg_q = total_quality_points / len(data["segments"])

            if max_price and max_price > 0:
                price_score = 5.0 * (1.0 - (data["total_price"] / max_price))
            else:
                price_score = 2.5

            base_wjp = (avg_q + (price_score * w_price)) / total_w

            final_wjp = base_wjp - (data["stopovers"] * 0.1)

            data["wjp"] = round(max(0.0, final_wjp), 2)
            results.append(data)

        if sort_by == "wjp":
            # Dla rankingu zawsze chcemy malejąco (najlepsze wyniki na górze)
            results.sort(key=lambda x: x["wjp"], reverse=True)
        elif sort_by == "price":
            # Tutaj słuchamy parametru 'reverse' z Streamlit
            results.sort(key=lambda x: x["total_price"], reverse=reverse)
        elif sort_by == "duration":
            # Tutaj również słuchamy parametru 'reverse'
            results.sort(key=lambda x: x["total_duration"], reverse=reverse)
    return {"results": results}
