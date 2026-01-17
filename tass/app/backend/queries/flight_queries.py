"""Neo4j queries and WJP calculation for flight recommendations."""

from typing import Dict, List, Optional, Tuple


def normalize_weights(
    w_price: float, w_comfort: float, w_wifi: float, w_service: float
) -> Tuple[float, float, float, float, float]:
    """
    Normalize weights to sum to 1.

    Returns: (w_comfort, w_wifi, w_service, w_price, total_w)
    """
    total_w = w_comfort + w_wifi + w_service + w_price

    if total_w > 0:
        w_comfort = w_comfort / total_w
        w_wifi = w_wifi / total_w
        w_service = w_service / total_w
        w_price = w_price / total_w
    else:
        total_w = 1
        w_comfort = w_wifi = w_service = w_price = 0.25

    return w_comfort, w_wifi, w_service, w_price, total_w


def calculate_wjp_score(
    segments: List[Dict],
    total_price: float,
    stopovers: int,
    w_comfort: float,
    w_wifi: float,
    w_service: float,
    w_price: float,
    max_price: Optional[float] = None,
) -> float:
    """
    Calculate WJP (Weighted Journey Performance) score.

    Args:
        segments: List of flight segments with airline ratings
        total_price: Total price of the journey
        stopovers: Number of stopovers
        w_comfort: Normalized weight for comfort (0-1)
        w_wifi: Normalized weight for wifi (0-1)
        w_service: Normalized weight for service (0-1)
        w_price: Normalized weight for price (0-1)
        max_price: Maximum price for score calculation (optional)

    Returns:
        WJP score (0-5 range, higher is better)
    """
    # Calculate quality score for each segment
    total_quality_points = 0.0

    for seg in segments:
        s_wifi = seg.get("wifi") or 2.5
        s_comfort = seg.get("comfort") or 2.5
        s_service = seg.get("service") or 2.5
        s_rec = (seg.get("recommended") or 50) / 20.0

        # Quality formula: weighted sum of comfort, wifi, service + recommendation bonus
        q = s_comfort * w_comfort + s_wifi * w_wifi + s_service * w_service + s_rec * 0.1

        # Penalty for low review count
        if seg.get("reviews", 0) < 10:
            q *= 0.8

        total_quality_points += q

    # Average quality across segments
    avg_q = total_quality_points / len(segments)

    # Price score calculation
    if max_price and max_price > 0:
        price_score = 5.0 * (1.0 - (total_price / max_price))
    else:
        price_score = 2.5

    # Base WJP score
    total_w = w_comfort + w_wifi + w_service + w_price
    base_wjp = (avg_q + (price_score * w_price)) / total_w

    # Apply stopover penalty
    final_wjp = base_wjp - (stopovers * 0.1)

    return max(0.0, final_wjp)


def get_direct_flights_query() -> str:
    """
    Get Neo4j query for direct flights from an airport.

    Optimized to use indexes:
    - Airport.iata (unique constraint index)
    - Airport.latitude, Airport.longitude (range indexes)
    - Airline.icao (unique constraint index)

    Returns:
        Cypher query string
    """
    return """
    MATCH (origin:Airport {iata: $origin_iata})
    WHERE origin.iata IS NOT NULL

    MATCH (origin)-[f:FLIGHTS]->(dest:Airport)
    WHERE dest.latitude IS NOT NULL
      AND dest.longitude IS NOT NULL
      AND f.price IS NOT NULL
      AND f.duration IS NOT NULL

    OPTIONAL MATCH (airline:Airline {icao: f.airline_icao})

    RETURN
        dest.iata as destination_iata,
        dest.name as destination_name,
        dest.city as destination_city,
        dest.country as destination_country,
        [origin.iata, dest.iata] as route,
        f.airline_icao as airline,
        f.price as price,
        f.duration as duration,
        coalesce(f.reviews_count, 0) as reviews_count,
        coalesce(toInteger(airline.seat_comfort), 0) as comfort,
        coalesce(toInteger(airline.wifi_connectivity), 0) as wifi,
        coalesce(toInteger(airline.staff_service), 0) as service,
        coalesce(toInteger(airline.food_beverages), 0) as food,
        coalesce(toInteger(airline.inflight_entertainment), 0) as entertainment,
        coalesce(toInteger(airline.recommended), 0) as recommended,
        0 as stopovers

    ORDER BY f.price ASC
    LIMIT 100
    """


def get_one_stopover_flights_query() -> str:
    """
    Get Neo4j query for flights with exactly one stopover.

    Optimized to use indexes:
    - Airport.iata (unique constraint index)
    - Airport.latitude, Airport.longitude (range indexes)
    - Airline.icao (unique constraint index)

    Returns:
        Cypher query string
    """
    return """
    MATCH (origin:Airport {iata: $origin_iata})
    WHERE origin.iata IS NOT NULL

    MATCH path = (origin)-[:FLIGHTS*2]->(dest:Airport)
    WHERE dest.latitude IS NOT NULL
      AND dest.longitude IS NOT NULL
      AND length(path) = 2

    WITH path, relationships(path) as rels
    WHERE all(f IN rels WHERE f.price IS NOT NULL AND f.duration IS NOT NULL)

    UNWIND rels as rel
    OPTIONAL MATCH (airline:Airline {icao: rel.airline_icao})

    WITH path,
         collect({
            airline: rel.airline_icao,
            price: rel.price,
            duration: rel.duration,
            reviews: coalesce(rel.reviews_count, 0),
            comfort: coalesce(toInteger(airline.seat_comfort), 0),
            wifi: coalesce(toInteger(airline.wifi_connectivity), 0),
            service: coalesce(toInteger(airline.staff_service), 0),
            food: coalesce(toInteger(airline.food_beverages), 0),
            entertainment: coalesce(toInteger(airline.inflight_entertainment), 0),
            recommended: coalesce(toInteger(airline.recommended), 0)
         }) as segments,
         nodes(path) as airports

    WITH
        airports[0].iata as origin_iata,
        airports[-1] as dest,
        [n IN airports | n.iata] as route,
        reduce(s = 0, seg IN segments | s + seg.price) as total_price,
        reduce(d = 0, seg IN segments | d + seg.duration) as total_duration,
        segments

    RETURN
        dest.iata as destination_iata,
        dest.name as destination_name,
        dest.city as destination_city,
        dest.country as destination_country,
        route,
        total_price as price,
        total_duration as duration,
        segments,
        1 as stopovers

    ORDER BY total_price ASC
    LIMIT 50
    """
