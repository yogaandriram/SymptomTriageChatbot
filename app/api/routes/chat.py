from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.client import get_db
from app.db.models import Session, ConversationHistory
from app.schemas.chat import ChatMessage, ChatResponse
from app.agent.graph import app_graph
from langchain_core.messages import HumanMessage
from app.api.auth import verify_api_key
import uuid

router = APIRouter()

@router.post("/message", response_model=ChatResponse, dependencies=[Depends(verify_api_key)])
async def chat_message(chat_msg: ChatMessage, db: AsyncSession = Depends(get_db)):
    try:
        session_uuid = uuid.UUID(chat_msg.session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    result = await db.execute(select(Session).where(Session.id == session_uuid))
    db_session = result.scalar_one_or_none()
    
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if db_session.status != "active":
        raise HTTPException(status_code=400, detail="Session is no longer active")

    user_history = ConversationHistory(
        session_id=db_session.id,
        role="user",
        content=chat_msg.message
    )
    db.add(user_history)
    await db.commit()

    config = {"configurable": {"thread_id": str(db_session.id)}}
    
    current_state = app_graph.get_state(config)
    
    if current_state.values:
        input_data = {
            "messages": [HumanMessage(content=chat_msg.message)]
        }
    else:
        input_data = {
            "session_id": str(db_session.id),
            "patient_id": str(db_session.patient_id),
            "messages": [HumanMessage(content=chat_msg.message)],
            "extracted_symptoms": [],
            "missing_info": [],
            "clarification_count": 0,
            "is_complete": False
        }
    
    try:
        final_state = await app_graph.ainvoke(input_data, config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    ai_response = final_state["messages"][-1].content if final_state["messages"] else "Maaf, terjadi kesalahan."
    
    ai_history = ConversationHistory(
        session_id=db_session.id,
        role="assistant",
        content=ai_response
    )
    db.add(ai_history)
    
    if final_state.get("is_complete"):
        db_session.status = "completed"
        db_session.urgency_flag = final_state.get("urgency_flag")
        
    await db.commit()
    
    return ChatResponse(
        session_id=str(db_session.id),
        response=ai_response,
        extracted_symptoms=final_state.get("extracted_symptoms", []),
        current_state=final_state.get("current_node", "unknown"),
        is_complete=final_state.get("is_complete", False)
    )
