from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict

class UrgencyFlag(BaseModel):
    flag: str = Field(..., description="DARURAT | SEGERA | NORMAL")
    reason: str = Field(..., description="Alasan flag urgensi")

class Condition(BaseModel):
    name: str
    confidence: float
    description: Optional[str] = None

class DoctorSummary(BaseModel):
    patient_id: str
    session_id: str
    symptoms: List[Dict[str, Any]]
    possible_conditions: List[Condition]
    urgency_flag: str
    urgency_reason: Optional[str] = None
    duration_summary: Optional[str] = None
    history_notes: Optional[str] = None
