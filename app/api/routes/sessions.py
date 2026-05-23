from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.client import get_db
from app.db.models import Session
from app.schemas.session import SessionCreate, SessionResponse
from app.api.auth import verify_api_key

router = APIRouter()

@router.post("/", response_model=SessionResponse, dependencies=[Depends(verify_api_key)])
async def create_session(session_data: SessionCreate, db: AsyncSession = Depends(get_db)):
    new_session = Session(patient_id=session_data.patient_id)
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)
    return new_session
