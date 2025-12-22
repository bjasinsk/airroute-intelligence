from loguru import logger
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME


def main():
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
        logger.info("Connection established.")

        # code from https://neo4j.com/docs/python-manual/current/query-simple/
        '''
        summary = driver.execute_query(
            """
            CREATE (a:Person {name: $name})
            CREATE (b:Person {name: $friendName})
            CREATE (a)-[:KNOWS]->(b)
            """,
            name="Alice",
            friendName="David",
            database_=NEO4J_DATABASE,
        ).summary
        logger.info(
            "Created {nodes_created} nodes in {time} ms.".format(
                nodes_created=summary.counters.nodes_created, time=summary.result_available_after
            )
        )
        '''

        records, summary, keys = driver.execute_query(
            """
            MATCH (p:Person)-[:KNOWS]->(:Person)
            RETURN p.name AS name
            """,
            database_=NEO4J_DATABASE,
        )

        # Loop through results and do something with them
        for record in records:
            logger.info(record.data())  # get record as dict

        # Summary information
        logger.info(
            "The query `{query}` returned {records_count} records in {time} ms.".format(
                query=summary.query, records_count=len(records), time=summary.result_available_after
            )
        )


if __name__ == "__main__":
    main()
