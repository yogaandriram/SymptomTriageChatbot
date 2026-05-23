from app.agent.state import ConversationState
from app.graph_db.client import neo4j_client

async def analyze_node(state: ConversationState) -> dict:
    symptoms = state.get("extracted_symptoms", [])
    symptom_names = [s.get("normalized_name", s.get("symptom", "").lower()) for s in symptoms if s.get("symptom")]
    
    matches = []
    if symptom_names:
        query = """
        MATCH (s:Symptom)-[r:INDICATES]->(c:Condition)
        WHERE s.normalized_name IN $symptoms
        RETURN c.name as condition, sum(r.confidence) as score
        ORDER BY score DESC LIMIT 3
        """
        try:
            records = await neo4j_client.execute_query(query, {"symptoms": symptom_names})
            matches = [{"condition": r["condition"], "score": r["score"]} for r in records]
        except Exception:
            pass
        
    return {
        "pattern_matches": matches,
        "current_node": "analyze"
    }
