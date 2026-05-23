from langchain_groq import ChatGroq
from app.config import settings
from app.schemas.symptom import ExtractedSymptom
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel
from typing import List

class ExtractionOutput(BaseModel):
    symptoms: List[ExtractedSymptom]

llm = ChatGroq(
    api_key=settings.groq_api_key,
    model=settings.groq_model_extraction,
    temperature=0
)

structured_llm = llm.with_structured_output(ExtractionOutput)

extraction_prompt = ChatPromptTemplate.from_messages([
    ("system", """Anda adalah asisten ekstraksi medis.
Teks input adalah pesan terbaru dari pasien.
Anda juga diberikan daftar gejala yang SUDAH terekstrak sejauh ini: {existing_symptoms}

Tugas Anda:
1. Ekstrak HANYA gejala yang secara eksplisit disebutkan oleh pasien dalam input saat ini. JANGAN mengarang gejala lain.
2. Jika ada lebih dari satu gejala, pisahkan menjadi item yang berbeda.
3. JIKA pasien TIDAK menyebutkan durasi atau tingkat keparahan, Anda WAJIB mengosongkan nilainya (null/None). JANGAN menebak angka atau kata-kata.
4. Jika pasien memberikan informasi durasi/keparahan, gabungkan dengan gejala yang relevan.
5. JANGAN pernah menambahkan key JSON yang tidak ada di schema (seperti normalized_name).
Jika tidak ada informasi valid, kembalikan list kosong.
"""),
    ("human", "{text}")
])

extraction_chain = extraction_prompt | structured_llm
