from typing import TypedDict, List, Optional, Annotated
from langchain_core.messages import BaseMessage

def add_messages(left: list, right: list):
    return left + right

class ConversationState(TypedDict):
    session_id: str
    patient_id: str
    messages: Annotated[List[BaseMessage], add_messages]
    extracted_symptoms: List[dict]
    missing_info: List[str]
    clarification_count: int
    pattern_matches: List[dict]
    urgency_flag: Optional[str]
    urgency_reason: Optional[str]
    is_complete: bool
    current_node: str
