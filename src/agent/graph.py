from langgraph.graph import END, START, StateGraph
from src.agent.nodes import AgentNodes, MAX_TOOL_ITERATIONS, WRITE_TOOL_NAMES
from src.agent.state import AgentState


def route_by_intent(state: AgentState) -> str:
    intent = state.get("intent")
    if intent == "POLICY_OR_PRODUCT_FAQ":
        return "hybrid_rag"
    if intent == "OUT_OF_SCOPE":
        return "response_synthesizer"
    return "tool_reasoning"


def route_after_reasoning(state: AgentState) -> str:
    last_message = state["messages"][-1]
    tool_calls = getattr(last_message, "tool_calls", None)
    if not tool_calls:
        return END
    if state.get("tool_iterations", 0) >= MAX_TOOL_ITERATIONS:
        return END
    if any(tc["name"] in WRITE_TOOL_NAMES for tc in tool_calls):
        return "hitl_gate"
    return "execute_tools"


def route_after_hitl(state: AgentState) -> str:
    if state.get("hitl_approved"):
        return "execute_tools"
    return "tool_reasoning"


def build_agent_graph(checkpointer=None):
    nodes = AgentNodes()
    workflow = StateGraph(AgentState)

    workflow.add_node("intent_router", nodes.intent_router)
    workflow.add_node("tool_reasoning", nodes.tool_reasoning)
    workflow.add_node("hitl_gate", nodes.hitl_gate)
    workflow.add_node("execute_tools", nodes.execute_tools)
    workflow.add_node("hybrid_rag", nodes.hybrid_rag)
    workflow.add_node("response_synthesizer", nodes.response_synthesizer)

    workflow.add_edge(START, "intent_router")
    workflow.add_conditional_edges(
        "intent_router",
        route_by_intent,
        {
            "tool_reasoning": "tool_reasoning",
            "hybrid_rag": "hybrid_rag",
            "response_synthesizer": "response_synthesizer",
        },
    )
    workflow.add_conditional_edges(
        "tool_reasoning",
        route_after_reasoning,
        {
            "hitl_gate": "hitl_gate",
            "execute_tools": "execute_tools",
            END: END,
        },
    )
    workflow.add_conditional_edges(
        "hitl_gate",
        route_after_hitl,
        {
            "execute_tools": "execute_tools",
            "tool_reasoning": "tool_reasoning",
        },
    )
    workflow.add_edge("execute_tools", "tool_reasoning")
    workflow.add_edge("hybrid_rag", "response_synthesizer")
    workflow.add_edge("response_synthesizer", END)

    return workflow.compile(checkpointer=checkpointer)
