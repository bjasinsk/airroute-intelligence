"""Script to explore Neo4j database structure and statistics."""

from loguru import logger
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME


def explore_database():
    """Explore the Neo4j database and print statistics."""

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
        logger.info("Connection established.")

        # Count nodes
        logger.info("\n=== NODE STATISTICS ===")

        # Count Airports
        result = driver.execute_query(
            "MATCH (a:Airport) RETURN count(a) as count",
            database_=NEO4J_DATABASE,
        )
        airport_count = result.records[0]["count"]
        logger.info(f"Total Airports: {airport_count}")

        # Count Airlines
        result = driver.execute_query(
            "MATCH (a:Airline) RETURN count(a) as count",
            database_=NEO4J_DATABASE,
        )
        airline_count = result.records[0]["count"]
        logger.info(f"Total Airlines: {airline_count}")

        # Count relationships
        logger.info("\n=== RELATIONSHIP STATISTICS ===")

        # Count FLIGHTS relationships
        result = driver.execute_query(
            "MATCH ()-[r:FLIGHTS]->() RETURN count(r) as count",
            database_=NEO4J_DATABASE,
        )
        flights_count = result.records[0]["count"]
        logger.info(f"Total FLIGHTS relationships: {flights_count}")

        # Count OPERATED_BY relationships
        result = driver.execute_query(
            "MATCH ()-[r:OPERATED_BY]->() RETURN count(r) as count",
            database_=NEO4J_DATABASE,
        )
        operated_by_count = result.records[0]["count"]
        logger.info(f"Total OPERATED_BY relationships: {operated_by_count}")

        # Sample Airport data
        logger.info("\n=== SAMPLE AIRPORT DATA ===")
        result = driver.execute_query(
            """
            MATCH (a:Airport)
            RETURN a.iata as iata, a.name as name, a.city as city,
                   a.country as country, a.latitude as lat, a.longitude as lon
            LIMIT 5
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(
                f"  {record['iata']}: {record['name']} ({record['city']}, {record['country']}) "
                f"[{record['lat']}, {record['lon']}]"
            )

        # Sample Airline data
        logger.info("\n=== SAMPLE AIRLINE DATA ===")
        result = driver.execute_query(
            """
            MATCH (a:Airline)
            RETURN a.icao as icao, a.name as name,
                   a.seat_comfort as comfort, a.recommended as recommended,
                   a.overall_score as score
            LIMIT 5
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(
                f"  {record['icao']}: {record['name']} "
                f"(comfort: {record['comfort']}, recommended: {record['recommended']}%, "
                f"score: {record['score']})"
            )

        # Sample FLIGHTS relationships
        logger.info("\n=== SAMPLE FLIGHTS DATA ===")
        result = driver.execute_query(
            """
            MATCH (origin:Airport)-[f:FLIGHTS]->(dest:Airport)
            RETURN origin.iata as origin, dest.iata as dest,
                   f.airline_icao as airline, f.price as price,
                   f.duration as duration, f.score as score,
                   f.reviews_count as reviews
            LIMIT 5
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(
                f"  {record['origin']} -> {record['dest']} ({record['airline']}): "
                f"€{record['price']}, {record['duration']}min, "
                f"score: {record['score']}, reviews: {record['reviews']}"
            )

        # Airport with most outgoing flights
        logger.info("\n=== AIRPORTS WITH MOST OUTGOING FLIGHTS ===")
        result = driver.execute_query(
            """
            MATCH (a:Airport)-[f:FLIGHTS]->()
            RETURN a.iata as iata, a.name as name, a.city as city,
                   count(f) as outgoing_flights
            ORDER BY outgoing_flights DESC
            LIMIT 10
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(f"  {record['iata']} ({record['city']}): {record['outgoing_flights']} outgoing flights")

        # Airport with most incoming flights
        logger.info("\n=== AIRPORTS WITH MOST INCOMING FLIGHTS ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->(a:Airport)
            RETURN a.iata as iata, a.name as name, a.city as city,
                   count(f) as incoming_flights
            ORDER BY incoming_flights DESC
            LIMIT 10
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(f"  {record['iata']} ({record['city']}): {record['incoming_flights']} incoming flights")

        # Airlines with most routes
        logger.info("\n=== AIRLINES WITH MOST ROUTES ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->()
            WITH f.airline_icao as airline_icao, count(f) as route_count
            MATCH (a:Airline {icao: airline_icao})
            RETURN a.name as name, a.icao as icao, route_count
            ORDER BY route_count DESC
            LIMIT 10
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(f"  {record['name']} ({record['icao']}): {record['route_count']} routes")

        # Price statistics
        logger.info("\n=== PRICE STATISTICS ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->()
            WHERE f.price IS NOT NULL
            RETURN min(f.price) as min_price, max(f.price) as max_price,
                   avg(f.price) as avg_price,
                   percentileCont(f.price, 0.5) as median_price
            """,
            database_=NEO4J_DATABASE,
        )
        record = result.records[0]
        logger.info(f"  Min price: €{record['min_price']:.2f}")
        logger.info(f"  Max price: €{record['max_price']:.2f}")
        logger.info(f"  Avg price: €{record['avg_price']:.2f}")
        logger.info(f"  Median price: €{record['median_price']:.2f}")

        # Duration statistics
        logger.info("\n=== DURATION STATISTICS ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->()
            WHERE f.duration IS NOT NULL
            RETURN min(f.duration) as min_duration, max(f.duration) as max_duration,
                   avg(f.duration) as avg_duration,
                   percentileCont(f.duration, 0.5) as median_duration
            """,
            database_=NEO4J_DATABASE,
        )
        record = result.records[0]
        logger.info(f"  Min duration: {record['min_duration']:.0f} minutes")
        logger.info(f"  Max duration: {record['max_duration']:.0f} minutes")
        logger.info(f"  Avg duration: {record['avg_duration']:.0f} minutes")
        logger.info(f"  Median duration: {record['median_duration']:.0f} minutes")

        # Score statistics
        logger.info("\n=== ROUTE SCORE STATISTICS ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->()
            WHERE f.score IS NOT NULL
            RETURN min(f.score) as min_score, max(f.score) as max_score,
                   avg(f.score) as avg_score,
                   percentileCont(f.score, 0.5) as median_score
            """,
            database_=NEO4J_DATABASE,
        )
        record = result.records[0]
        logger.info(f"  Min score: {record['min_score']:.2f}")
        logger.info(f"  Max score: {record['max_score']:.2f}")
        logger.info(f"  Avg score: {record['avg_score']:.2f}")
        logger.info(f"  Median score: {record['median_score']:.2f}")

        # Countries with most airports
        logger.info("\n=== COUNTRIES WITH MOST AIRPORTS ===")
        result = driver.execute_query(
            """
            MATCH (a:Airport)
            RETURN a.country as country, count(a) as airport_count
            ORDER BY airport_count DESC
            LIMIT 10
            """,
            database_=NEO4J_DATABASE,
        )
        for record in result.records:
            logger.info(f"  {record['country']}: {record['airport_count']} airports")

        # Days of the week distribution
        logger.info("\n=== FLIGHT DAYS DISTRIBUTION ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->()
            WHERE f.days IS NOT NULL
            UNWIND f.days as day
            RETURN day, count(day) as count
            ORDER BY day
            """,
            database_=NEO4J_DATABASE,
        )
        days_map = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday", 5: "Friday", 6: "Saturday", 7: "Sunday"}
        for record in result.records:
            day_name = days_map.get(record["day"], str(record["day"]))
            logger.info(f"  {day_name}: {record['count']} flights")


if __name__ == "__main__":
    explore_database()
