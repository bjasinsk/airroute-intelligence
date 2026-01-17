"""Neo4j queries for airport data."""


def get_all_airports_query() -> str:
    """
    Get Neo4j query to fetch all airports with coordinates and flight counts.

    Optimized to use indexes:
    - Airport.latitude (range index)
    - Airport.longitude (range index)
    - Filters early to reduce the number of nodes processed

    Returns:
        Cypher query string
    """
    return """
    MATCH (a:Airport)
    WHERE a.latitude IS NOT NULL
      AND a.longitude IS NOT NULL
      AND a.iata IS NOT NULL

    OPTIONAL MATCH (a)-[f:FLIGHTS]->()

    RETURN
        a.iata as iata,
        a.name as name,
        a.city as city,
        a.country as country,
        a.latitude as latitude,
        a.longitude as longitude,
        count(f) as outgoing_flights_count

    ORDER BY outgoing_flights_count DESC
    """
