from app.agent.state import ConversationState
from langchain_core.messages import AIMessage
from app.graph_db.queries import save_session_to_graph

async def summarize_node(state: ConversationState) -> dict:
    urgency = state.get("urgency_flag", "NORMAL")
    msg = AIMessage(content=f"Terima kasih atas informasinya. Proses triase awal telah selesai dan saya akan segera meneruskan rangkuman ini kepada dokter. (Status Urgensi: {urgency})")
    
    try:
        await save_session_to_graph(
            session_id=state.get("session_id", ""),
            patient_id=state.get("patient_id", ""),
            symptoms=state.get("extracted_symptoms", [])
        )
    except Exception as e:
        print(f"Failed to save to graph: {e}")
    
    return {
        "messages": [msg],
        "is_complete": True,
        "current_node": "summarize"
    }
