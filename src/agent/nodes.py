import json
from typing import Any
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.types import interrupt
from pydantic import BaseModel
from src.agent.prompts import (
    CIRCUIT_BREAKER_PROMPT,
    INTENT_ROUTER_PROMPT,
    OUT_OF_SCOPE_PROMPT,
    RAG_NOT_FOUND_MESSAGE,
    RAG_SYNTHESIZER_PROMPT,
    TOOL_REASONING_PROMPT,
)
from src.agent.state import AgentState, IntentType
from src.config import settings
from src.rag.retriever import PolicyRetriever
from src.tools.rag_tools import search_knowledge_base
from src.tools.read_tools import get_order_and_shipment_details, list_user_orders
from src.tools.write_tools import (
    cancel_order,
    create_refund_or_replacement_ticket,
    escalate_to_human,
)

WRITE_TOOL_NAMES = {
    "cancel_order",
    "create_refund_or_replacement_ticket",
    "escalate_to_human",
}
MAX_TOOL_ITERATIONS = 4


class IntentClassification(BaseModel):
    intent: IntentType


def extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        return "".join(parts)
    return str(content)


class AgentNodes:
    def __init__(self, model_name: str = "gemini-3.5-flash-lite"):
        self.llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=settings.google_api_key,
            temperature=0,
            max_retries=2,
            timeout=20,
        )
        self.tools = [
            list_user_orders,
            get_order_and_shipment_details,
            search_knowledge_base,
            cancel_order,
            create_refund_or_replacement_ticket,
            escalate_to_human,
        ]
        self.tools_by_name = {t.name: t for t in self.tools}
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        self.intent_llm = self.llm.with_structured_output(IntentClassification)
        self.retriever = PolicyRetriever()

    async def intent_router(self, state: AgentState, config: RunnableConfig) -> dict:
        button_intent = (config or {}).get("configurable", {}).get("button_intent")
        if button_intent:
            return {
                "intent": button_intent,
                "tool_iterations": 0,
                "hitl_approved": None,
            }

        dialogue_messages = [
            m
            for m in state["messages"]
            if isinstance(m, HumanMessage)
            or (isinstance(m, AIMessage) and not getattr(m, "tool_calls", None))
        ]
        recent_messages = dialogue_messages[-4:]
        result = await self.intent_llm.ainvoke(
            [SystemMessage(content=INTENT_ROUTER_PROMPT)] + recent_messages
        )
        return {
            "intent": result.intent,
            "tool_iterations": 0,
            "hitl_approved": None,
        }

    async def tool_reasoning(self, state: AgentState, config: RunnableConfig) -> dict:
        if state.get("tool_iterations", 0) >= MAX_TOOL_ITERATIONS:
            messages = [SystemMessage(content=CIRCUIT_BREAKER_PROMPT)] + state["messages"]
            response = await self.llm.ainvoke(messages, config=config)
            return {"messages": [response]}

        order_details = state.get("selected_order_details")
        details_text = (
            json.dumps(order_details, indent=2, default=str)
            if order_details
            else "No order selected."
        )
        system_prompt = TOOL_REASONING_PROMPT.format(
            selected_order_details=details_text
        )
        messages = [SystemMessage(content=system_prompt)] + state["messages"]
        response = await self.llm_with_tools.ainvoke(messages, config=config)
        return {"messages": [response]}

    async def hitl_gate(self, state: AgentState) -> dict:
        last_message = state["messages"][-1]
        pending_calls = [
            tc for tc in last_message.tool_calls if tc["name"] in WRITE_TOOL_NAMES
        ]
        confirmation_payload = {
            "actions": [
                {"name": tc["name"], "args": tc["args"]} for tc in pending_calls
            ],
            "message": f"Please confirm action: {pending_calls[0]['name']} with {pending_calls[0]['args']}",
        }
        decision = interrupt(confirmation_payload)
        approved = bool(
            decision.get("approved") if isinstance(decision, dict) else decision
        )
        if approved:
            return {"hitl_approved": True}

        declined_messages = [
            ToolMessage(
                content=json.dumps({"status": "rejected", "reason": "User declined confirmation."}),
                tool_call_id=tc["id"],
            )
            for tc in last_message.tool_calls
        ]
        return {
            "messages": declined_messages,
            "hitl_approved": False,
        }

    async def execute_tools(self, state: AgentState, config: RunnableConfig) -> dict:
        last_message = state["messages"][-1]
        tool_messages = []
        for tc in last_message.tool_calls:
            try:
                tool_fn = self.tools_by_name[tc["name"]]
                result = await tool_fn.ainvoke(tc["args"], config=config)
                payload = json.dumps(result, default=str)
            except Exception:
                payload = json.dumps(
                    {"status": "error", "message": "Service temporarily unavailable. Please try again or escalate to human support."}
                )
            tool_messages.append(
                ToolMessage(
                    content=payload,
                    tool_call_id=tc["id"],
                )
            )
        return {
            "messages": tool_messages,
            "tool_iterations": state.get("tool_iterations", 0) + 1,
        }

    async def hybrid_rag(self, state: AgentState) -> dict:
        last_message = state["messages"][-1]
        query = extract_text(last_message.content)
        chunks = await self.retriever.retrieve(query=query, limit=3, alpha=0.5)
        if not chunks:
            return {"rag_context": "", "rag_found": False}

        context_text = "\n\n---\n\n".join(
            f"[{c['source']} | {c['heading']}]\n{c['content']}" for c in chunks
        )
        return {"rag_context": context_text, "rag_found": True}

    async def response_synthesizer(self, state: AgentState) -> dict:
        if state.get("intent") == "OUT_OF_SCOPE":
            messages = [SystemMessage(content=OUT_OF_SCOPE_PROMPT)] + state["messages"][-3:]
            response = await self.llm.ainvoke(messages)
            return {"messages": [response], "rag_context": "", "rag_found": False}

        if not state.get("rag_found", False):
            return {
                "messages": [AIMessage(content=RAG_NOT_FOUND_MESSAGE)],
                "rag_context": "",
                "rag_found": False,
            }

        system_prompt = RAG_SYNTHESIZER_PROMPT.format(context=state.get("rag_context", ""))
        messages = [SystemMessage(content=system_prompt)] + state["messages"]
        response = await self.llm.ainvoke(messages)
        return {"messages": [response], "rag_context": "", "rag_found": False}
