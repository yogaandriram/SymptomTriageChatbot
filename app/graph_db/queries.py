from app.graph_db.client import neo4j_client
from app.chains.embedding_chain import get_embedding

async def save_session_to_graph(session_id: str, patient_id: str, symptoms: list[dict]):
    if not symptoms:
        return
        
    for s in symptoms:
        name = s.get("symptom")
        if not name:
            continue
            
        normalized_name = s.get("normalized_name", name.lower().strip().replace(" ", "_"))
        severity = s.get("severity", 0)
        duration = s.get("duration", "")
        
        embedding = get_embedding(normalized_name)
        
        query = """
        MERGE (p:Patient {id: $patient_id})
        MERGE (sess:Session {id: $session_id})
        ON CREATE SET sess.patient_id = $patient_id, sess.created_at = datetime()
        
        MERGE (sym:Symptom {normalized_name: $normalized_name})
        ON CREATE SET sym.name = $name
        SET sym.embedding = $embedding
        
        MERGE (p)-[:HAS_SYMPTOM {session_id: $session_id, severity: $severity, duration: $duration}]->(sym)
        MERGE (sess)-[:CONTAINS]->(sym)
        """
        
        params = {
            "patient_id": patient_id,
            "session_id": session_id,
            "normalized_name": normalized_name,
            "name": name,
            "severity": severity,
            "duration": duration,
            "embedding": embedding
        }
        await neo4j_client.execute_query(query, params)
        
    if len(symptoms) > 1:
        symptom_names = [s.get("normalized_name", s.get("symptom", "").lower().strip().replace(" ", "_")) for s in symptoms if s.get("symptom")]
        co_occur_query = """
        UNWIND $symptoms AS s1
        UNWIND $symptoms AS s2
        WITH s1, s2 WHERE s1 < s2
        MATCH (sym1:Symptom {normalized_name: s1})
        MATCH (sym2:Symptom {normalized_name: s2})
        MERGE (sym1)-[r:CO_OCCURS_WITH]-(sym2)
        ON CREATE SET r.frequency = 1, r.weight = 0.1
        ON MATCH SET r.frequency = coalesce(r.frequency, 0) + 1, r.weight = coalesce(r.weight, 0.1) + 0.05
        """
        await neo4j_client.execute_query(co_occur_query, {"symptoms": symptom_names})
