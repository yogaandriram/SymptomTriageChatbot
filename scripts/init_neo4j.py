import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.graph_db.client import neo4j_client

async def init_neo4j():
    print("Initializing Neo4J Constraints...")
    constraints = [
        "CREATE CONSTRAINT symptom_name IF NOT EXISTS FOR (s:Symptom) REQUIRE s.normalized_name IS UNIQUE;",
        "CREATE CONSTRAINT condition_icd IF NOT EXISTS FOR (c:Condition) REQUIRE c.icd_code IS UNIQUE;"
    ]
    
    for query in constraints:
        print(f"Running: {query}")
        await neo4j_client.execute_query(query)
        
    print("Neo4J constraints initialization complete.")
    await neo4j_client.close()

if __name__ == "__main__":
    asyncio.run(init_neo4j())
