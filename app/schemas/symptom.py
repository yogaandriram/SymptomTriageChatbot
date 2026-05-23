from pydantic import BaseModel, Field
from typing import Optional, List

class ExtractedSymptom(BaseModel):
    symptom: str = Field(..., description="Nama gejala utama")
    duration: Optional[str] = Field(None, description="Durasi gejala (misal: '1 hari', '2 minggu')")
    severity: Optional[int] = Field(None, ge=1, le=10, description="Tingkat keparahan 1-10")
    associated: List[str] = Field(default_factory=list, description="Gejala penyerta")

class SymptomNode(BaseModel):
    name: str
    normalized_name: str
