import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from src.db.models import Order, OrderItem


class OrderService:
    SUPPORT_OPTIONS_BY_STATUS = {
        "PLACED": [
            {"label": "Where is my order?", "message": "Where is my order?", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Cancel my order", "message": "I want to cancel my order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Change delivery address", "message": "I want to change the delivery address for this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Payment issue with this order", "message": "I have a payment issue with this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"},
        ],
        "CONFIRMED": [
            {"label": "Where is my order?", "message": "Where is my order?", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Cancel my order", "message": "I want to cancel my order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Change delivery address", "message": "I want to change the delivery address for this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Payment issue with this order", "message": "I have a payment issue with this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"},
        ],
        "PACKED": [
            {"label": "Where is my order?", "message": "Where is my order?", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Want to cancel my order", "message": "I want to cancel my order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Payment issue with this order", "message": "I have a payment issue with this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"},
        ],
        "IN_TRANSIT": [
            {"label": "Where is my order?", "message": "Where is my order?", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Want to cancel my order", "message": "I want to cancel my order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Payment issue with this order", "message": "I have a payment issue with this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"},
        ],
        "DELIVERED": [
            {"label": "Issue with the delivered order", "message": "I have an issue with my delivered order and would like to speak with a human support agent.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Payment issue with this order", "message": "I have a payment issue with this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"},
        ],
        "CANCELLED": [
            {"label": "Check refund status", "message": "What is the refund status for this cancelled order?", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Payment issue with this order", "message": "I have a payment issue with this order.", "button_intent": "ORDER_OPS", "action": "CHAT"},
            {"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"},
        ],
    }

    @classmethod
    def get_support_options(cls, status: str) -> list[dict]:
        return cls.SUPPORT_OPTIONS_BY_STATUS.get(
            status,
            [{"label": "Issue with another order", "message": None, "button_intent": None, "action": "MAIN_MENU"}],
        )

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_orders(self, user_id: uuid.UUID, limit: int = 5) -> list[dict]:
        result = await self.db.execute(
            select(Order)
            .where(Order.user_id == user_id)
            .options(selectinload(Order.items).selectinload(OrderItem.product))
            .order_by(Order.created_at.desc())
            .limit(limit)
        )
        orders = result.scalars().all()

        return [
            {
                "order_id": o.order_id,
                "status": o.status,
                "total_amount_inr": float(o.total_amount_inr),
                "payment_method": o.payment_method,
                "payment_status": o.payment_status,
                "created_at": o.created_at.isoformat(),
                "items": [
                    {"name": item.product.name, "quantity": item.quantity}
                    for item in o.items
                ],
            }
            for o in orders
        ]

    async def get_order_details(self, user_id: uuid.UUID, order_id: str) -> dict:
        result = await self.db.execute(
            select(Order)
            .where(Order.order_id == order_id, Order.user_id == user_id)
            .options(
                selectinload(Order.items).selectinload(OrderItem.product),
                selectinload(Order.shipment),
                selectinload(Order.tickets),
            )
        )
        order = result.scalar_one_or_none()

        if not order:
            return {"found": False, "error": "Order not found or does not belong to you."}

        shipment_info = None
        if order.shipment:
            shipment_info = {
                "carrier": order.shipment.carrier,
                "awb_number": order.shipment.awb_number,
                "current_hub": order.shipment.current_hub,
                "eta": order.shipment.eta.isoformat(),
                "delay_reason": order.shipment.delay_reason,
            }

        return {
            "found": True,
            "order_id": order.order_id,
            "status": order.status,
            "total_amount_inr": float(order.total_amount_inr),
            "payment_method": order.payment_method,
            "payment_status": order.payment_status,
            "shipping_address": order.shipping_address,
            "created_at": order.created_at.isoformat(),
            "delivered_at": order.delivered_at.isoformat() if order.delivered_at else None,
            "items": [
                {
                    "sku_id": item.sku_id,
                    "name": item.product.name,
                    "quantity": item.quantity,
                    "unit_price_inr": float(item.unit_price_inr),
                }
                for item in order.items
            ],
            "shipment": shipment_info,
            "tickets": [
                {
                    "ticket_id": t.ticket_id,
                    "ticket_type": t.ticket_type,
                    "status": t.status,
                    "reason": t.reason,
                }
                for t in order.tickets
            ],
            "support_options": self.get_support_options(order.status),
        }

    async def cancel_order(self, user_id: uuid.UUID, order_id: str, reason: str) -> dict:
        result = await self.db.execute(
            select(Order)
            .where(Order.order_id == order_id, Order.user_id == user_id)
            .with_for_update()
        )
        order = result.scalar_one_or_none()

        if not order:
            return {"eligible": False, "reason": "Order not found or does not belong to you."}

        if order.status not in ("PLACED", "CONFIRMED"):
            return {
                "eligible": False,
                "reason": f"Order cannot be cancelled because its current status is {order.status}.",
            }

        order.status = "CANCELLED"
        order.updated_at = datetime.now(timezone.utc)
        if order.payment_method in ("UPI", "CARD") and order.payment_status == "PAID":
            order.payment_status = "REFUND_INITIATED"

        await self.db.commit()

        return {
            "eligible": True,
            "order_id": order.order_id,
            "new_status": order.status,
            "payment_status": order.payment_status,
            "reason": reason,
        }
