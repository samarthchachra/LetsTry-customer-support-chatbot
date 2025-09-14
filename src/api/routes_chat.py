import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from src.agent.nodes import extract_text
from src.agent.state import IntentType
from src.auth.auth import get_current_user_id
from src.db.session import get_db
from src.services.order_service import OrderService

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


class ChatRequest(BaseModel):
    thread_id: str
    message: str
    selected_order_id: str | None = None
    button_intent: IntentType | None = None


class ConfirmRequest(BaseModel):
    thread_id: str
    approved: bool


def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


async def stream_graph_run(graph, payload, config: dict):
    yield format_sse("status", {"message": "Thinking..."})

    try:
        async for event in graph.astream_events(payload, config=config, version="v2"):
            kind = event.get("event")
            node = event.get("metadata", {}).get("langgraph_node", "")

            if kind == "on_chain_start":
                if node == "hybrid_rag":
                    yield format_sse("status", {"message": "Searching policies..."})
                elif node == "execute_tools":
                    yield format_sse("status", {"message": "Updating order details..."})
                elif node == "hitl_gate":
                    yield format_sse("status", {"message": "Preparing confirmation..."})

            elif kind == "on_chat_model_stream" and node in (
                "tool_reasoning",
                "response_synthesizer",
            ):
                chunk = event.get("data", {}).get("chunk")
                if chunk and not getattr(chunk, "tool_call_chunks", None):
                    text = extract_text(chunk.content)
                    if text:
                        yield format_sse("token", {"text": text})

        snapshot = await graph.aget_state(config)
        for task in snapshot.tasks:
            if getattr(task, "interrupts", None):
                yield format_sse("confirmation", task.interrupts[0].value)
                break

        yield format_sse("done", {})
    except Exception as exc:
        yield format_sse("error", {"message": str(exc)})


@router.post("/stream")
async def chat_stream(
    body: ChatRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    order_details = None
    if body.selected_order_id:
        service = OrderService(db)
        details = await service.get_order_details(
            user_id=uuid.UUID(user_id),
            order_id=body.selected_order_id,
        )
        if not details.get("found"):
            raise HTTPException(status_code=404, detail="Selected order not found")
        order_details = details

    config = {
        "configurable": {
            "thread_id": body.thread_id,
            "user_id": user_id,
        }
    }
    if body.button_intent:
        config["configurable"]["button_intent"] = body.button_intent

    input_state = {
        "messages": [HumanMessage(content=body.message)],
        "selected_order_id": body.selected_order_id,
        "selected_order_details": order_details,
    }
    graph = request.app.state.agent_graph
    return StreamingResponse(
        stream_graph_run(graph, input_state, config),
        media_type="text/event-stream",
    )


@router.post("/confirm")
async def chat_confirm(
    body: ConfirmRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
):
    config = {
        "configurable": {
            "thread_id": body.thread_id,
            "user_id": user_id,
        }
    }
    graph = request.app.state.agent_graph
    return StreamingResponse(
        stream_graph_run(graph, Command(resume={"approved": body.approved}), config),
        media_type="text/event-stream",
    )
