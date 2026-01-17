import math

from fastapi import APIRouter, HTTPException
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME

router = APIRouter()


@router.get("/search-flights/")
def search_flights(
    start_airport: str,
    end_airport: str,
    page: int = 1,
    page_size: int = 25,
):
    # Validate parameters
    if page < 1:
        raise HTTPException(status_code=400, detail="Page must be >= 1")
    if page_size < 1 or page_size > 100:
        raise HTTPException(status_code=400, detail="Page size must be between 1 and 100")

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        # Count total matching flights
        count_query = """
            MATCH (a:Airport {iata: $start_iata})-[f:FLIGHTS]->(b:Airport {iata: $end_iata})
            RETURN COUNT(f) AS total_count
        """
        count_records, _, _ = driver.execute_query(
            count_query, start_iata=start_airport.upper(), end_iata=end_airport.upper(), database_=NEO4J_DATABASE
        )
        total_count = count_records[0]["total_count"] if count_records else 0

        # Calculate pagination metadata
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1
        if page > total_pages:
            page = total_pages

        skip = (page - 1) * page_size
        has_next = page < total_pages
        has_previous = page > 1

        # Fetch paginated results
        query = """
            MATCH (a:Airport {iata: $start_iata})-[f:FLIGHTS]->(b:Airport {iata: $end_iata})
            RETURN
            a.iata AS start,
            b.iata AS end,
            f.days AS day,
            f.price AS price,
            f.duration AS duration,
            f.airline_icao AS airline
            SKIP $skip LIMIT $limit
        """
        records, _, _ = driver.execute_query(
            query,
            start_iata=start_airport.upper(),
            end_iata=end_airport.upper(),
            skip=skip,
            limit=page_size,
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
