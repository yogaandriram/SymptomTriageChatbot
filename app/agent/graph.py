from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from app.agent.state import ConversationState
from app.agent.nodes.greet import greet_node
from app.agent.nodes.gather import gather_node
from app.agent.nodes.clarify import clarify_node
from app.agent.nodes.analyze import analyze_node
from app.agent.nodes.urgency import urgency_node
from app.agent.nodes.summarize import summarize_node

def route_after_gather(state: ConversationState):
    if state.get("is_complete"):
        return "analyze"
    return "clarify"

def route_after_clarify(state: ConversationState):
    if state.get("is_complete"):
        return "analyze"
    return END

workflow = StateGraph(ConversationState)

workflow.add_node("greet", greet_node)
workflow.add_node("gather_symptoms", gather_node)
workflow.add_node("clarify", clarify_node)
workflow.add_node("analyze", analyze_node)
workflow.add_node("urgency_check", urgency_node)
workflow.add_node("summarize", summarize_node)

workflow.add_edge("greet", END)

workflow.add_conditional_edges(
    "gather_symptoms",
    route_after_gather,
    {
        "clarify": "clarify",
        "analyze": "analyze"
    }
)

workflow.add_conditional_edges(
    "clarify",
    route_after_clarify,
    {
        "analyze": "analyze",
        END: END
    }
)

workflow.add_edge("analyze", "urgency_check")
workflow.add_edge("urgency_check", "summarize")
workflow.add_edge("summarize", END)

workflow.set_entry_point("gather_symptoms")

memory = MemorySaver()
app_graph = workflow.compile(checkpointer=memory)
