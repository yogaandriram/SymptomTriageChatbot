from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class ChatMessage(BaseModel):
    session_id: str
    message: str = Field(..., description="Pesan bebas dari pasien")

class ChatResponse(BaseModel):
    session_id: str
    response: str = Field(..., description="Balasan dari chatbot")
    extracted_symptoms: List[Dict[str, Any]] = Field(default_factory=list, description="Gejala yang telah diekstrak sejauh ini")
    current_state: str = Field(..., description="Node aktif saat ini di LangGraph")
    is_complete: bool = Field(default=False, description="Apakah sesi triase sudah selesai")
