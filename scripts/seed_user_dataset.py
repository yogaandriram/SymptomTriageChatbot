import asyncio
import sys
import os
import json
import re

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.graph_db.client import neo4j_client

async def run():
    print("Membaca file disease_dataset.md...")
    with open("disease_dataset.md", "r", encoding="utf-8") as f:
        content = f.read()
    
    # Extract JSON array
    match = re.search(r'\[.*\]', content, re.DOTALL)
    if not match:
        print("Gagal menemukan array JSON di file markdown.")
        return
        
    diseases = json.loads(match.group(0))
    print(f"Total penyakit yang akan dilatih: {len(diseases)}")
    
    # Hapus data yang lama agar tidak tumpang tindih
    print("Menghapus database lama...")
    await neo4j_client.execute_query("MATCH (n) DETACH DELETE n")
    
    print("Melatih AI dengan dataset baru...")
    for item in diseases:
        # Create condition
        q_cond = """
        MERGE (c:Condition {name: $name})
        ON CREATE SET c.description = $desc
        ON MATCH SET c.description = $desc
        """
        await neo4j_client.execute_query(q_cond, {"name": item["name"], "desc": item["desc"]})
        
        # Add symptoms
        for sym_name in item["symptoms"]:
            norm = sym_name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("/", "_").replace("-", "_")
            q_sym = """
            MATCH (c:Condition {name: $cond_name})
            MERGE (s:Symptom {normalized_name: $norm})
            ON CREATE SET s.name = $sym_name
            MERGE (s)-[r:INDICATES]->(c)
            ON CREATE SET r.confidence = 0.85
            """
            await neo4j_client.execute_query(q_sym, {"cond_name": item["name"], "norm": norm, "sym_name": sym_name})
            
    print("Proses Seeding (Pelatihan) Selesai!")
    await neo4j_client.close()

if __name__ == "__main__":
    asyncio.run(run())
