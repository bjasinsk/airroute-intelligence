from fastapi import APIRouter
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME

router = APIRouter()


@router.get("/search-flights/")
def search_flights(
    start_airport: str,
    end_airport: str,
):
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        query = """
            MATCH (a:Airport {iata: $start_iata})-[f:FLIGHTS]->(b:Airport {iata: $end_iata})
            RETURN 
            a.iata AS start,
            b.iata AS end, 
            f.days AS day, 
            f.price AS price, 
            f.duration AS duration, 
            f.airline_icao AS airline
        """
        records, _, _ = driver.execute_query(
            query, start_iata=start_airport.upper(), end_iata=end_airport.upper(), database_=NEO4J_DATABASE
        )
        results = [record.data() for record in records]
    return {"results": results}
