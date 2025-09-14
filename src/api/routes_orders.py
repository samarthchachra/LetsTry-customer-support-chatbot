import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.auth.auth import get_current_user_id
from src.db.models import Order, SupportTicket
from src.db.session import get_db
from src.services.order_service import OrderService

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


@router.get("")
async def list_my_orders(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    orders = await service.list_orders(user_id=uuid.UUID(user_id), limit=20)
    return {"orders": orders}


@router.get("/{order_id}")
async def get_my_order_detail(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    details = await service.get_order_details(
        user_id=uuid.UUID(user_id),
        order_id=order_id,
    )
    if not details.get("found"):
        raise HTTPException(status_code=404, detail=details.get("error", "Order not found"))
    return details


@router.get("/{order_id}/tickets")
async def list_order_tickets(
    order_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    uid = uuid.UUID(user_id)
    order_res = await db.execute(
        select(Order).where(Order.order_id == order_id, Order.user_id == uid)
    )
    if not order_res.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Order not found")

    tickets_res = await db.execute(
        select(SupportTicket)
        .where(SupportTicket.order_id == order_id, SupportTicket.user_id == uid)
        .order_by(SupportTicket.created_at.desc())
    )
    tickets = [
        {
            "ticket_id": t.ticket_id,
            "order_id": t.order_id,
            "ticket_type": t.ticket_type,
            "status": t.status,
            "reason": t.reason,
            "amount_inr": float(t.amount_inr) if t.amount_inr else None,
            "created_at": t.created_at.isoformat(),
        }
        for t in tickets_res.scalars().all()
    ]
    return {"order_id": order_id, "tickets": tickets}
