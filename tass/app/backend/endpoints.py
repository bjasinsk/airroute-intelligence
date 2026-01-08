from typing import List

from fastapi import APIRouter, Query
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME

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
):
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        path_limit = max_stops + 1

        query = f"""
            MATCH path = (a:Airport {{iata: $start_iata}})-[:FLIGHTS*1..{path_limit}]->(b:Airport {{iata: $end_iata}})
            WHERE all(f IN relationships(path) WHERE any(day IN $selected_days WHERE day IN f.days))
            
            AND all(f IN relationships(path) WHERE (f.score >= $min_score OR f.score IS NULL))
            AND ($max_price IS NULL OR reduce(s = 0, f IN relationships(path) | s + f.price) <= $max_price)
            AND ($max_duration IS NULL OR reduce(d = 0, f IN relationships(path) | d + f.duration) <= $max_duration)
            
            RETURN 
                [n IN nodes(path) | n.iata] AS route,
                size(relationships(path)) - 1 AS stopovers,
                reduce(s = 0, f IN relationships(path) | s + f.price) AS total_price,
                reduce(d = 0, f IN relationships(path) | d + f.duration) AS total_duration,
                [f IN relationships(path) | {{
                    airline: f.airline_icao,
                    score: coalesce(f.score, 2.5), 
                    reviews: coalesce(f.reviews_count, 0),
                    comfort: coalesce(f.seat_comfort, 2.5)
                }}] AS segments
        """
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
        for record in records:
            data = record.data()
            results.append(data)

    return {"results": results}
