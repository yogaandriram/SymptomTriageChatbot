from app.agent.state import ConversationState
from langchain_core.messages import AIMessage

async def greet_node(state: ConversationState) -> dict:
    msg = AIMessage(content="Halo, saya asisten triase medis Anda. Keluhan apa yang Anda rasakan hari ini?")
    return {
        "messages": [msg],
        "current_node": "greet"
    }
