"""Script to create indexes and constraints in Neo4j database for optimal query performance."""

from loguru import logger
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME


def create_indexes():
    """Create indexes and constraints in Neo4j database."""

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
        logger.info("Connection established.")

        # List of indexes and constraints to create
        operations = [
            # Constraints (these create indexes automatically)
            {
                "name": "Unique constraint on Airport.iata",
                "query": "CREATE CONSTRAINT airport_iata_unique IF NOT EXISTS FOR (a:Airport) REQUIRE a.iata IS UNIQUE",
            },
            {
                "name": "Unique constraint on Airline.icao",
                "query": "CREATE CONSTRAINT airline_icao_unique IF NOT EXISTS FOR (a:Airline) REQUIRE a.icao IS UNIQUE",
            },
            # Range indexes for commonly queried properties
            {
                "name": "Index on Airport.city",
                "query": "CREATE INDEX airport_city_index IF NOT EXISTS FOR (a:Airport) ON (a.city)",
            },
            {
                "name": "Index on Airport.country",
                "query": "CREATE INDEX airport_country_index IF NOT EXISTS FOR (a:Airport) ON (a.country)",
            },
            {
                "name": "Index on Airport.latitude",
                "query": "CREATE INDEX airport_latitude_index IF NOT EXISTS FOR (a:Airport) ON (a.latitude)",
            },
            {
                "name": "Index on Airport.longitude",
                "query": "CREATE INDEX airport_longitude_index IF NOT EXISTS FOR (a:Airport) ON (a.longitude)",
            },
            {
                "name": "Index on Airline.name",
                "query": "CREATE INDEX airline_name_index IF NOT EXISTS FOR (a:Airline) ON (a.name)",
            },
            {
                "name": "Index on Airline.recommended",
                "query": "CREATE INDEX airline_recommended_index IF NOT EXISTS FOR (a:Airline) ON (a.recommended)",
            },
            {
                "name": "Index on Airline.seat_comfort",
                "query": "CREATE INDEX airline_seat_comfort_index IF NOT EXISTS FOR (a:Airline) ON (a.seat_comfort)",
            },
            {
                "name": "Index on Airline.wifi_connectivity",
                "query": "CREATE INDEX airline_wifi_index IF NOT EXISTS FOR (a:Airline) ON (a.wifi_connectivity)",
            },
            {
                "name": "Index on Airline.staff_service",
                "query": "CREATE INDEX airline_staff_service_index IF NOT EXISTS FOR (a:Airline) ON (a.staff_service)",
            },
            # Text indexes for search capabilities
            {
                "name": "Text index on Airport.name",
                "query": "CREATE TEXT INDEX airport_name_text IF NOT EXISTS FOR (a:Airport) ON (a.name)",
            },
            {
                "name": "Text index on Airport.city",
                "query": "CREATE TEXT INDEX airport_city_text IF NOT EXISTS FOR (a:Airport) ON (a.city)",
            },
            {
                "name": "Text index on Airline.name",
                "query": "CREATE TEXT INDEX airline_name_text IF NOT EXISTS FOR (a:Airline) ON (a.name)",
            },
        ]

        logger.info(f"Creating {len(operations)} indexes and constraints...")

        for operation in operations:
            try:
                logger.info(f"  Creating: {operation['name']}")
                driver.execute_query(operation["query"], database_=NEO4J_DATABASE)
                logger.success(f"  ✓ {operation['name']} created successfully")
            except Exception as e:
                logger.warning(f"  ✗ Failed to create {operation['name']}: {e}")

        # Show all indexes
        logger.info("\n=== LISTING ALL INDEXES ===")
        result = driver.execute_query("SHOW INDEXES", database_=NEO4J_DATABASE)
        for record in result.records:
            index_name = record.get("name", "N/A")
            index_type = record.get("type", "N/A")
            labels = record.get("labelsOrTypes", [])
            properties = record.get("properties", [])
            state = record.get("state", "N/A")
            logger.info(f"  {index_name}: {index_type} on {labels} ({properties}) - {state}")

        # Show all constraints
        logger.info("\n=== LISTING ALL CONSTRAINTS ===")
        result = driver.execute_query("SHOW CONSTRAINTS", database_=NEO4J_DATABASE)
        for record in result.records:
            constraint_name = record.get("name", "N/A")
            constraint_type = record.get("type", "N/A")
            labels = record.get("labelsOrTypes", [])
            properties = record.get("properties", [])
            logger.info(f"  {constraint_name}: {constraint_type} on {labels} ({properties})")


if __name__ == "__main__":
    create_indexes()
