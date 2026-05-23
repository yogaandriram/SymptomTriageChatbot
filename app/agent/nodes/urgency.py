from app.agent.state import ConversationState

RED_FLAG_SYMPTOMS = [
    "nyeri dada", "chest pain",
    "sesak napas", "shortness of breath",
    "kelumpuhan", "paralysis",
    "kehilangan kesadaran", "syncope",
    "pendarahan tidak berhenti",
    "nyeri kepala mendadak sangat parah"
]

async def urgency_node(state: ConversationState) -> dict:
    symptoms = state.get("extracted_symptoms", [])
    
    urgency_flag = "NORMAL"
    urgency_reason = "Gejala tidak menunjukkan tanda bahaya akut"
    
    for s in symptoms:
        sym_name = s.get("symptom", "").lower()
        if any(flag in sym_name for flag in RED_FLAG_SYMPTOMS):
            urgency_flag = "DARURAT"
            urgency_reason = f"Gejala red-flag terdeteksi: {sym_name}"
            break
            
    if urgency_flag != "DARURAT":
        max_severity = max([s.get("severity", 0) for s in symptoms if s.get("severity") is not None] + [0])
        if max_severity >= 8:
            urgency_flag = "DARURAT"
            urgency_reason = f"Tingkat keparahan sangat tinggi: {max_severity}/10"
        elif max_severity >= 5 or len(symptoms) >= 4:
            urgency_flag = "SEGERA"
            urgency_reason = "Beberapa gejala memerlukan evaluasi dokter segera"

    return {
        "urgency_flag": urgency_flag,
        "urgency_reason": urgency_reason,
        "current_node": "urgency_check"
    }
