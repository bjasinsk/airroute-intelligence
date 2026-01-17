"""Script to check WAW and LOT positions in rankings."""

from loguru import logger
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME


def check_rankings():
    """Check WAW and LOT positions in various rankings."""

    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
        logger.info("Connection established.")

        # Check LOT position in airlines with most routes
        logger.info("\n=== LOT POSITION IN AIRLINES WITH MOST ROUTES ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->()
            WITH f.airline_icao as airline_icao, count(f) as route_count
            MATCH (a:Airline {icao: airline_icao})
            WITH a.name as name, a.icao as icao, route_count
            ORDER BY route_count DESC
            WITH collect({name: name, icao: icao, route_count: route_count}) as all_airlines
            UNWIND range(0, size(all_airlines)-1) as idx
            WITH idx + 1 as position, all_airlines[idx] as airline
            WHERE airline.icao = 'LOT'
            RETURN position, airline.name as name, airline.icao as icao, airline.route_count as route_count
            """,
            database_=NEO4J_DATABASE,
        )

        if result.records:
            record = result.records[0]
            logger.info(f"  Position: {record['position']}")
            logger.info(f"  Airline: {record['name']} ({record['icao']})")
            logger.info(f"  Number of routes: {record['route_count']}")
        else:
            logger.info("  LOT not found in rankings")

        # Check WAW position in airports with most outgoing flights
        logger.info("\n=== WAW POSITION IN AIRPORTS WITH MOST OUTGOING FLIGHTS (HUB AIRPORTS) ===")
        result = driver.execute_query(
            """
            MATCH (a:Airport)-[f:FLIGHTS]->()
            WITH a.iata as iata, a.name as name, a.city as city, count(f) as outgoing_flights
            ORDER BY outgoing_flights DESC
            WITH collect({iata: iata, name: name, city: city, outgoing_flights: outgoing_flights}) as all_airports
            UNWIND range(0, size(all_airports)-1) as idx
            WITH idx + 1 as position, all_airports[idx] as airport
            WHERE airport.iata = 'WAW'
            RETURN position, airport.iata as iata, airport.name as name,
                   airport.city as city, airport.outgoing_flights as outgoing_flights
            """,
            database_=NEO4J_DATABASE,
        )

        if result.records:
            record = result.records[0]
            logger.info(f"  Position: {record['position']}")
            logger.info(f"  Airport: {record['iata']} - {record['name']} ({record['city']})")
            logger.info(f"  Number of outgoing flights: {record['outgoing_flights']}")
        else:
            logger.info("  WAW not found in rankings")

        # Check WAW position in airports with most incoming flights
        logger.info("\n=== WAW POSITION IN AIRPORTS WITH MOST INCOMING FLIGHTS (DESTINATION AIRPORTS) ===")
        result = driver.execute_query(
            """
            MATCH ()-[f:FLIGHTS]->(a:Airport)
            WITH a.iata as iata, a.name as name, a.city as city, count(f) as incoming_flights
            ORDER BY incoming_flights DESC
            WITH collect({iata: iata, name: name, city: city, incoming_flights: incoming_flights}) as all_airports
            UNWIND range(0, size(all_airports)-1) as idx
            WITH idx + 1 as position, all_airports[idx] as airport
            WHERE airport.iata = 'WAW'
            RETURN position, airport.iata as iata, airport.name as name,
                   airport.city as city, airport.incoming_flights as incoming_flights
            """,
            database_=NEO4J_DATABASE,
        )

        if result.records:
            record = result.records[0]
            logger.info(f"  Position: {record['position']}")
            logger.info(f"  Airport: {record['iata']} - {record['name']} ({record['city']})")
            logger.info(f"  Number of incoming flights: {record['incoming_flights']}")
        else:
            logger.info("  WAW not found in rankings")


if __name__ == "__main__":
    check_rankings()
