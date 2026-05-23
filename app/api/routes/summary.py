from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.client import get_db
from app.db.models import Session, ConversationHistory
from app.schemas.summary import DoctorSummary, Condition
from app.api.auth import verify_api_key
from app.graph_db.client import neo4j_client
import uuid
import json
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field
from typing import List
from app.config import settings

class ConditionRanking(BaseModel):
    name: str = Field(description="Nama penyakit")
    description: str = Field(description="Deskripsi klinis penyakit")
    confidence: float = Field(description="Skor keyakinan dari 0.0 hingga 0.95")

class RankingResult(BaseModel):
    conditions: List[ConditionRanking]

router = APIRouter()

@router.get("/{session_id}", response_model=DoctorSummary, dependencies=[Depends(verify_api_key)])
async def get_summary(session_id: str, db: AsyncSession = Depends(get_db)):
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    result = await db.execute(select(Session).where(Session.id == session_uuid))
    db_session = result.scalar_one_or_none()
    
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if db_session.status != "completed":
        raise HTTPException(status_code=400, detail="Session is not completed yet")
        
    symptoms_query = """
    MATCH (sess:Session {id: $session_id})-[:CONTAINS]->(sym:Symptom)
    MATCH (p:Patient {id: $patient_id})-[hs:HAS_SYMPTOM {session_id: $session_id}]->(sym)
    RETURN sym.name as symptom, hs.duration as duration, hs.severity as severity
    """
    symptoms_records = await neo4j_client.execute_query(symptoms_query, {"session_id": session_id, "patient_id": str(db_session.patient_id)})
    
    symptoms = []
    for r in symptoms_records:
        symptoms.append({
            "symptom": r["symptom"],
            "duration": r["duration"],
            "severity": r["severity"]
        })
        
    conditions = []
    if symptoms:
        query = """
        MATCH (sess:Session {id: $session_id})-[:CONTAINS]->(sym:Symptom)
        MATCH (kb_sym:Symptom)-[r:INDICATES]->(c:Condition)
        WHERE (
           kb_sym.normalized_name = sym.normalized_name
           OR ANY(word IN split(toLower(kb_sym.name), ' ') WHERE toLower(sym.name) CONTAINS word AND size(word) > 2)
           OR ANY(word IN split(toLower(sym.name), ' ') WHERE toLower(kb_sym.name) CONTAINS word AND size(word) > 2)
           OR kb_sym.normalized_name CONTAINS sym.normalized_name
        )
        AND NOT toLower(sym.name) IN ['sakit', 'nyeri', 'gejala', 'rasanya', 'banget', 'sekali', 'terasa', 'kambuh', 'lagi', 'sih', 'duh']
        AND size(sym.name) > 3
        
        WITH c, sym, kb_sym, r,
        [w IN split(toLower(sym.name), ' ') WHERE toLower(kb_sym.name) CONTAINS w AND size(w) > 2] AS matched_words
        
        WITH c, sym, kb_sym, r, size(matched_words) AS overlap_count, size(split(toLower(sym.name), ' ')) as total_words
        
        WITH c, sym, kb_sym, r, overlap_count, total_words,
        CASE
            WHEN kb_sym.normalized_name = sym.normalized_name THEN 4.0
            WHEN toLower(kb_sym.name) = toLower(sym.name) THEN 4.0
            WHEN overlap_count = total_words AND total_words > 1 THEN 3.5
            WHEN overlap_count = total_words AND total_words = 1 THEN 2.5
            WHEN kb_sym.normalized_name CONTAINS sym.normalized_name OR sym.normalized_name CONTAINS kb_sym.normalized_name THEN 2.0
            WHEN overlap_count > 1 THEN 1.5
            WHEN overlap_count = 1 THEN 0.5
            ELSE 0.0
        END AS match_weight
        
        WITH c, sym, max(r.confidence * match_weight) as conf
        RETURN c.name as name, c.description as description, sum(conf) as confidence
        ORDER BY confidence DESC LIMIT 10
        """
        
        cond_records = await neo4j_client.execute_query(query, {"session_id": session_id})
        
        raw_conditions = []
        for r in cond_records:
            raw_conditions.append({
                "name": r["name"],
                "description": r["description"],
                "confidence": float(r["confidence"])
            })
            
        if raw_conditions:
            max_score = max(c["confidence"] for c in raw_conditions)
            normalized_candidates = []
            for c in raw_conditions:
                normalized_conf = (c["confidence"] / max_score) * 0.95 if max_score > 0 else 0.0
                normalized_candidates.append({
                    "name": c["name"],
                    "description": c["description"],
                    "base_score": normalized_conf
                })
            
            # Fetch conversation history for LLM context
            history_result = await db.execute(select(ConversationHistory).where(ConversationHistory.session_id == session_uuid).order_by(ConversationHistory.timestamp))
            history_records = history_result.scalars().all()
            chat_context = "\n".join([f"{r.role.upper()}: {r.content}" for r in history_records])
            
            if len(normalized_candidates) > 1:
                # LLM Re-ranking
                llm = ChatGroq(
                    api_key=settings.groq_api_key,
                    model=settings.groq_model_analysis, 
                    temperature=0.1
                )
                parser = JsonOutputParser(pydantic_object=RankingResult)
                
                prompt = PromptTemplate(
                    template="""Anda adalah Dokter Spesialis Triase Senior. Tugas Anda adalah memilih 1 penyakit (Diagnosis Utama) paling masuk akal (dari daftar 10 kandidat yang ditarik dari database) berdasarkan konteks keluhan pasien.
                    
                    Riwayat Percakapan Pasien:
                    {chat_context}
                    
                    Gejala Ekstraksi Kaku:
                    {symptoms}
                    
                    10 Kandidat Penyakit dari Database (Kasar):
                    {candidates}
                    
                    Instruksi:
                    1. Analisis konteks cerita pasien secara mendalam (misal: apakah dia habis kebanjiran? apakah dia makan berlemak? apakah dia hamil?). Konteks cerita jauh lebih penting dari ekstrak gejala kaku.
                    2. Pilih tepat 1 penyakit teratas dari kandidat yang paling cocok dengan cerita medis pasien sebagai Diagnosis Utama. Jika kandidat tidak ada yang cocok sama sekali, Anda boleh memberikan diagnosis di luar daftar kandidat.
                    3. Berikan nilai confidence (0.0 hingga 0.95).
                    
                    {format_instructions}""",
                    input_variables=["chat_context", "symptoms", "candidates"],
                    partial_variables={"format_instructions": parser.get_format_instructions()}
                )
                
                chain = prompt | llm | parser
                try:
                    result = await chain.ainvoke({
                        "chat_context": chat_context,
                        "symptoms": json.dumps(symptoms, indent=2),
                        "candidates": json.dumps(normalized_candidates, indent=2)
                    })
                    
                    for c in result.get("conditions", [])[:1]:
                        conditions.append(Condition(
                            name=c["name"],
                            description=c["description"],
                            confidence=c["confidence"]
                        ))
                except Exception as e:
                    # Fallback to pure math
                    for c in normalized_candidates[:1]:
                        conditions.append(Condition(
                            name=c["name"],
                            description=c["description"],
                            confidence=c["base_score"]
                        ))
            else:
                for c in normalized_candidates[:1]:
                    conditions.append(Condition(
                        name=c["name"],
                        description=c["description"],
                        confidence=c["base_score"]
                    ))

    return DoctorSummary(
        patient_id=str(db_session.patient_id),
        session_id=str(db_session.id),
        symptoms=symptoms,
        possible_conditions=conditions,
        urgency_flag=db_session.urgency_flag or "NORMAL",
        urgency_reason="Dievaluasi secara otomatis berdasarkan parameter graph knowledge base."
    )
