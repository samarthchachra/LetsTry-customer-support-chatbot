import uuid
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from src.db.session import AsyncSessionLocal
from src.services.order_service import OrderService


def get_session_user_id(config: RunnableConfig | None) -> uuid.UUID:
    if not config or "user_id" not in config.get("configurable", {}):
        raise ValueError("Missing user_id in RunnableConfig")
    return uuid.UUID(str(config["configurable"]["user_id"]))


@tool(
    description="List the current user's recent orders with status, total amount, payment details, and item summaries."
)
async def list_user_orders(limit: int = 5, config: RunnableConfig = None) -> list[dict]:
    user_id = get_session_user_id(config)
    async with AsyncSessionLocal() as db:
        service = OrderService(db)
        return await service.list_orders(user_id=user_id, limit=limit)


@tool(
    description="Get full details for a specific order_id (e.g. ORD-1001), including items, billing, shipment tracking, ETA, delay reason, and any support tickets."
)
async def get_order_and_shipment_details(order_id: str, config: RunnableConfig = None) -> dict:
    user_id = get_session_user_id(config)
    async with AsyncSessionLocal() as db:
        service = OrderService(db)
        return await service.get_order_details(user_id=user_id, order_id=order_id)
