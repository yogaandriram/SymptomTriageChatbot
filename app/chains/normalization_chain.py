from langchain_groq import ChatGroq
from app.config import settings
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

class NormalizedSymptom(BaseModel):
    normalized_name: str = Field(description="Istilah medis standar atau nama gejala baku (lowercase, dipisah underscore, e.g., 'nyeri_kepala', 'nausea')")

llm = ChatGroq(
    api_key=settings.groq_api_key,
    model=settings.groq_model_extraction,
    temperature=0
)

structured_llm = llm.with_structured_output(NormalizedSymptom)

prompt = ChatPromptTemplate.from_messages([
    ("system", "Ubah gejala medis yang disebutkan pengguna menjadi istilah baku atau istilah medis standar. Gunakan huruf kecil, tanpa spasi (gunakan underscore). Contoh: 'pusing banget' -> 'nyeri_kepala', 'mual' -> 'nausea', 'mencret' -> 'diare'."),
    ("human", "{symptom}")
])

normalization_chain = prompt | structured_llm
