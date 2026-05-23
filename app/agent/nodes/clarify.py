from app.agent.state import ConversationState
from langchain_core.messages import AIMessage
from app.config import settings
from langchain_groq import ChatGroq
from app.graph_db.client import neo4j_client

llm = ChatGroq(
    api_key=settings.groq_api_key,
    model=settings.groq_model_analysis,
    temperature=0.7
)

async def clarify_node(state: ConversationState) -> dict:
    missing = state.get("missing_info", [])
    count = state.get("clarification_count", 0)
    
    if not missing or count >= settings.max_clarification_turns:
        return {"current_node": "clarify", "is_complete": True}
        
    missing_str = ", ".join(missing)
    
    symptoms = state.get("extracted_symptoms", [])
    normalized_names = [s.get("normalized_name") for s in symptoms if s.get("normalized_name")]
    
    related_symptoms_str = ""
    if normalized_names:
        query = """
        MATCH (s:Symptom)-[r:CO_OCCURS_WITH]-(s2:Symptom)
        WHERE s.normalized_name IN $symptoms AND NOT s2.normalized_name IN $symptoms
        RETURN s2.name as name, sum(r.weight) as score
        ORDER BY score DESC LIMIT 2
        """
        try:
            records = await neo4j_client.execute_query(query, {"symptoms": normalized_names})
            if records:
                related = [r["name"] for r in records]
                related_symptoms_str = f" Selain itu, tanyakan secara halus apakah pasien juga mengalami keluhan penyerta seperti: {', '.join(related)}."
        except Exception:
            pass

    prompt = f"Tanyakan dengan ramah kepada pasien mengenai informasi keluhan medis yang masih kurang ini: {missing_str}.{related_symptoms_str}"
    
    response = await llm.ainvoke(prompt)
    
    return {
        "messages": [response],
        "clarification_count": count + 1,
        "current_node": "clarify"
    }
