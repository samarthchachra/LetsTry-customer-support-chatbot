import uuid
from datetime import datetime, timezone
from typing import Literal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import Order, SupportTicket


class TicketService:
    AUTO_APPROVE_HOURS = 48.0
    AUTO_APPROVE_MAX_AMOUNT = 500.0

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_refund_or_replacement(
        self,
        user_id: uuid.UUID,
        order_id: str,
        ticket_type: Literal["REFUND", "REPLACEMENT"],
        reason: str,
        affected_sku_ids: list[str],
    ) -> dict:
        order_res = await self.db.execute(
            select(Order).where(Order.order_id == order_id, Order.user_id == user_id)
        )
        order = order_res.scalar_one_or_none()

        if not order:
            return {"success": False, "reason": "Order not found or does not belong to you."}

        if order.status != "DELIVERED":
            return {
                "success": False,
                "reason": f"Refund or replacement is only available for DELIVERED orders. Current status is {order.status}.",
            }

        idempotency_key = f"{order_id}_{ticket_type}"
        existing_res = await self.db.execute(
            select(SupportTicket).where(SupportTicket.idempotency_key == idempotency_key)
        )
        existing = existing_res.scalar_one_or_none()
        if existing:
            return {
                "success": False,
                "duplicate": True,
                "ticket_id": existing.ticket_id,
                "status": existing.status,
                "reason": f"A {ticket_type} ticket already exists for order {order_id}.",
            }

        hours_since_delivery = 999.0
        if order.delivered_at:
            hours_since_delivery = (
                datetime.now(timezone.utc) - order.delivered_at
            ).total_seconds() / 3600

        amount = float(order.total_amount_inr)
        if (
            hours_since_delivery <= self.AUTO_APPROVE_HOURS
            and amount <= self.AUTO_APPROVE_MAX_AMOUNT
        ):
            ticket_status = "AUTO_APPROVED"
        else:
            ticket_status = "PENDING_HUMAN_REVIEW"

        ticket = SupportTicket(
            ticket_id=f"TKT-{uuid.uuid4().hex[:6].upper()}",
            order_id=order_id,
            user_id=user_id,
            ticket_type=ticket_type,
            reason=reason,
            affected_sku_ids=affected_sku_ids,
            amount_inr=order.total_amount_inr,
            status=ticket_status,
            idempotency_key=idempotency_key,
        )
        self.db.add(ticket)
        await self.db.commit()

        return {
            "success": True,
            "ticket_id": ticket.ticket_id,
            "order_id": order_id,
            "ticket_type": ticket_type,
            "status": ticket_status,
            "amount_inr": amount,
            "hours_since_delivery": round(hours_since_delivery, 1),
        }

    async def escalate_to_human(
        self,
        user_id: uuid.UUID,
        summary: str,
        urgency: Literal["LOW", "MEDIUM", "HIGH"],
        order_id: str | None = None,
    ) -> dict:
        if order_id:
            order_res = await self.db.execute(
                select(Order).where(Order.order_id == order_id, Order.user_id == user_id)
            )
            if not order_res.scalar_one_or_none():
                return {"success": False, "reason": "Order not found or does not belong to you."}

        ticket = SupportTicket(
            ticket_id=f"TKT-{uuid.uuid4().hex[:6].upper()}",
            order_id=order_id,
            user_id=user_id,
            ticket_type="HUMAN_ESCALATION",
            reason=f"[{urgency}] {summary}",
            status="OPEN",
        )
        self.db.add(ticket)
        await self.db.commit()

        return {
            "success": True,
            "ticket_id": ticket.ticket_id,
            "order_id": order_id,
            "urgency": urgency,
            "status": "OPEN",
        }
