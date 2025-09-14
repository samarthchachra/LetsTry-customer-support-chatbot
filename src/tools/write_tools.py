from typing import Literal
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from src.db.session import AsyncSessionLocal
from src.services.order_service import OrderService
from src.services.ticket_service import TicketService
from src.tools.read_tools import get_session_user_id


@tool(
    description="Cancel an order by order_id with a customer reason. Only succeeds if the order is in PLACED or CONFIRMED status."
)
async def cancel_order(order_id: str, reason: str, config: RunnableConfig = None) -> dict:
    user_id = get_session_user_id(config)
    async with AsyncSessionLocal() as db:
        service = OrderService(db)
        return await service.cancel_order(user_id=user_id, order_id=order_id, reason=reason)


@tool(
    description="Create a REFUND or REPLACEMENT support ticket for a DELIVERED order, specifying order_id, ticket_type, reason, and affected_sku_ids."
)
async def create_refund_or_replacement_ticket(
    order_id: str,
    ticket_type: Literal["REFUND", "REPLACEMENT"],
    reason: str,
    affected_sku_ids: list[str],
    config: RunnableConfig = None,
) -> dict:
    user_id = get_session_user_id(config)
    async with AsyncSessionLocal() as db:
        service = TicketService(db)
        return await service.create_refund_or_replacement(
            user_id=user_id,
            order_id=order_id,
            ticket_type=ticket_type,
            reason=reason,
            affected_sku_ids=affected_sku_ids,
        )


@tool(
    description="Escalate a complex or unresolved issue to human support with a concise summary, urgency (LOW, MEDIUM, HIGH), and optional order_id."
)
async def escalate_to_human(
    summary: str,
    urgency: Literal["LOW", "MEDIUM", "HIGH"],
    order_id: str | None = None,
    config: RunnableConfig = None,
) -> dict:
    user_id = get_session_user_id(config)
    async with AsyncSessionLocal() as db:
        service = TicketService(db)
        return await service.escalate_to_human(
            user_id=user_id,
            summary=summary,
            urgency=urgency,
            order_id=order_id,
        )
