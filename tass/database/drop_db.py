from loguru import logger
from neo4j import GraphDatabase

from tass.config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USERNAME


def main():
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
        logger.info("Connection established.")
        confirm = input("Are you sure you want to drop the database? type DROP to confirm: ")
        if confirm != "DROP":
            logger.info("Aborting database drop.")
            return

        records, summary, keys = driver.execute_query(
            """
            MATCH (n)
            DETACH DELETE n
            """,
            database_=NEO4J_DATABASE,
        )
        logger.info(
            "Deleted {records_count} records, {relation_count} relationships in {time} ms.".format(
                records_count=summary.counters.nodes_deleted,
                relation_count=summary.counters.relationships_deleted,
                time=summary.result_available_after,
            )
        )


if __name__ == "__main__":
    main()
