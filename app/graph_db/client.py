from neo4j import AsyncGraphDatabase
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class Neo4jClient:
    def __init__(self, uri, username, password):
        self._driver = AsyncGraphDatabase.driver(uri, auth=(username, password))

    async def close(self):
        await self._driver.close()

    async def verify_connectivity(self):
        try:
            await self._driver.verify_connectivity()
            logger.info("Successfully connected to Neo4j database")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j database: {e}")
            return False

    async def execute_query(self, query, parameters=None):
        async with self._driver.session() as session:
            try:
                result = await session.run(query, parameters)
                records = await result.data()
                return records
            except Exception as e:
                logger.error(f"Query failed: {e}")
                raise e

neo4j_client = Neo4jClient(
    uri=settings.neo4j_uri,
    username=settings.neo4j_username,
    password=settings.neo4j_password
)
