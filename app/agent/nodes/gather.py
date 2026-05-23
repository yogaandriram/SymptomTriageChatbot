from app.agent.state import ConversationState
from app.chains.extraction_chain import extraction_chain
from app.chains.normalization_chain import normalization_chain
from app.config import settings

async def gather_node(state: ConversationState) -> dict:
    last_message = state["messages"][-1].content if state["messages"] else ""
    
    current_symptoms = state.get("extracted_symptoms", [])
    existing_str = str(current_symptoms) if current_symptoms else "Belum ada"
    
    extracted = None
    for attempt in range(3):
        try:
            extracted = await extraction_chain.ainvoke({
                "text": last_message,
                "existing_symptoms": existing_str
            })
            break
        except Exception as e:
            if attempt == 2:
                print(f"Extraction failed completely: {e}")
                extracted = None
    
    if extracted and hasattr(extracted, 'symptoms'):
        for sym in extracted.symptoms:
            sym_dict = sym.model_dump()
            if not sym_dict.get("symptom"):
                continue
                
            matched = False
            extracted_dur = sym_dict.get("duration")
            extracted_sev = sym_dict.get("severity")
            
            for existing in current_symptoms:
                if sym_dict["symptom"].lower() in existing["symptom"].lower() or existing["symptom"].lower() in sym_dict["symptom"].lower():
                    if extracted_dur: existing["duration"] = extracted_dur
                    if extracted_sev: existing["severity"] = extracted_sev
                    matched = True
                    break
                    
            if not matched:
                try:
                    norm_res = await normalization_chain.ainvoke({"symptom": sym_dict["symptom"]})
                    if norm_res and norm_res.normalized_name:
                        sym_dict["normalized_name"] = norm_res.normalized_name
                    else:
                        sym_dict["normalized_name"] = sym_dict["symptom"].lower().strip().replace(" ", "_")
                except Exception:
                    sym_dict["normalized_name"] = sym_dict["symptom"].lower().strip().replace(" ", "_")
                    
                current_symptoms.append(sym_dict)
                
    # Distribusikan durasi & keparahan secara global jika ada yang baru terisi tapi yang lain kosong
    global_dur = next((s["duration"] for s in current_symptoms if s.get("duration")), None)
    global_sev = next((s["severity"] for s in current_symptoms if s.get("severity")), None)
    
    missing_info = []
    missing_dur_count = 0
    missing_sev_count = 0
    
    for sym in current_symptoms:
        if not sym.get("duration"):
            if global_dur: sym["duration"] = global_dur
            else: missing_dur_count += 1
            
        if not sym.get("severity"):
            if global_sev: sym["severity"] = global_sev
            else: missing_sev_count += 1
            
    if missing_dur_count > 0:
        missing_info.append("durasi/sejak kapan keluhan mulai dirasakan")
    if missing_sev_count > 0:
        missing_info.append("tingkat keparahan secara keseluruhan (skala 1-10)")
        
    if len(current_symptoms) < settings.min_symptoms_required:
        missing_info.append("keluhan atau gejala medis spesifik lainnya")
            
    is_complete = False
    if not missing_info and len(current_symptoms) >= settings.min_symptoms_required:
        is_complete = True
        
    return {
        "extracted_symptoms": current_symptoms,
        "missing_info": missing_info,
        "current_node": "gather_symptoms",
        "is_complete": is_complete
    }
