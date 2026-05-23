from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID

class SessionCreate(BaseModel):
    patient_id: UUID

class SessionResponse(BaseModel):
    id: UUID
    patient_id: UUID
    status: str
    urgency_flag: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
