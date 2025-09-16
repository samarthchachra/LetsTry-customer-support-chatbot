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
from src.db.session import AsyncSessionLocal, get_db
from src.services.conversation_service import ConversationService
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


async def _save_message(
    thread_id: str,
    role: str,
    content: str,
    intent: str | None = None,
    metadata_json: dict | None = None,
) -> None:
    if not content:
        return
    async with AsyncSessionLocal() as session:
        service = ConversationService(session)
        await service.add_message(
            thread_id=thread_id,
            role=role,
            content=content,
            intent=intent,
            metadata_json=metadata_json,
        )
        await session.commit()


async def stream_graph_run(graph, payload, config: dict):
    thread_id = config["configurable"]["thread_id"]
    assistant_chunks: list[str] = []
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
                        assistant_chunks.append(text)
                        yield format_sse("token", {"text": text})

        snapshot = await graph.aget_state(config)
        for task in snapshot.tasks:
            if getattr(task, "interrupts", None):
                interrupt_payload = task.interrupts[0].value
                await _save_message(
                    thread_id=thread_id,
                    role="confirmation",
                    content=str(interrupt_payload.get("message", "Confirmation required")),
                    metadata_json=interrupt_payload,
                )
                yield format_sse("confirmation", interrupt_payload)
                break

        if assistant_chunks:
            await _save_message(
                thread_id=thread_id,
                role="assistant",
                content="".join(assistant_chunks),
            )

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
    parsed_user_id = uuid.UUID(user_id)
    order_details = None
    if body.selected_order_id:
        service = OrderService(db)
        details = await service.get_order_details(
            user_id=parsed_user_id,
            order_id=body.selected_order_id,
        )
        if not details.get("found"):
            raise HTTPException(status_code=404, detail="Selected order not found")
        order_details = details

    convo_service = ConversationService(db)
    try:
        await convo_service.ensure_conversation(
            thread_id=body.thread_id,
            user_id=parsed_user_id,
            title=body.message,
            selected_order_id=body.selected_order_id,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="Thread belongs to another user")

    await convo_service.add_message(
        thread_id=body.thread_id,
        role="user",
        content=body.message,
        intent=body.button_intent,
    )
    await db.commit()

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
    db: AsyncSession = Depends(get_db),
):
    parsed_user_id = uuid.UUID(user_id)
    convo_service = ConversationService(db)
    try:
        await convo_service.ensure_conversation(
            thread_id=body.thread_id,
            user_id=parsed_user_id,
        )
    except PermissionError:
        raise HTTPException(status_code=403, detail="Thread belongs to another user")

    await convo_service.add_message(
        thread_id=body.thread_id,
        role="user",
        content="Confirmed action" if body.approved else "Rejected action",
        metadata_json={"approved": body.approved},
    )
    await db.commit()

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


@router.get("/conversations")
async def list_conversations(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    service = ConversationService(db)
    convos = await service.list_user_conversations(uuid.UUID(user_id))
    return [
        {
            "thread_id": c.thread_id,
            "title": c.title,
            "selected_order_id": c.selected_order_id,
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in convos
    ]


@router.get("/conversations/{thread_id}")
async def get_conversation(
    thread_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    service = ConversationService(db)
    messages = await service.get_conversation_messages(thread_id, uuid.UUID(user_id))
    if messages is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {
        "thread_id": thread_id,
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "intent": m.intent,
                "metadata": m.metadata_json,
                "created_at": m.created_at,
            }
            for m in messages
        ],
    }
