from typing import Annotated, Literal, Optional, TypedDict
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


IntentType = Literal[
    "POLICY_OR_PRODUCT_FAQ",
    "ORDER_OPS",
    "OUT_OF_SCOPE",
]


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    selected_order_id: Optional[str]
    selected_order_details: Optional[dict]
    intent: Optional[IntentType]
    rag_context: Optional[str]
    rag_found: bool
    tool_iterations: int
    hitl_approved: Optional[bool]
