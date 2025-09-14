import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from src.config import settings
from src.db.models import User
from src.services.order_service import OrderService
from src.services.ticket_service import TicketService


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(settings.database_url, echo=False)
    async with engine.connect() as conn:
        trans = await conn.begin()
        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await trans.rollback()
    await engine.dispose()


async def get_user_by_email(db: AsyncSession, email: str) -> User:
    res = await db.execute(select(User).where(User.email == email))
    return res.scalar_one()


@pytest.mark.asyncio
async def test_idor_get_order_blocked(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = OrderService(db_session)
    result = await service.get_order_details(priya.user_id, "ORD-1005")
    assert result["found"] is False


@pytest.mark.asyncio
async def test_idor_cancel_order_blocked(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = OrderService(db_session)
    result = await service.cancel_order(priya.user_id, "ORD-1005", "Test IDOR")
    assert result["eligible"] is False


@pytest.mark.asyncio
async def test_cancel_packed_order_blocked(db_session: AsyncSession):
    rahul = await get_user_by_email(db_session, "rahul@example.com")
    service = OrderService(db_session)
    result = await service.cancel_order(rahul.user_id, "ORD-1006", "Changed mind")
    assert result["eligible"] is False
    assert "PACKED" in result["reason"]


@pytest.mark.asyncio
async def test_cancel_placed_order_succeeds(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = OrderService(db_session)
    result = await service.cancel_order(priya.user_id, "ORD-1001", "Ordered by mistake")
    assert result["eligible"] is True
    assert result["new_status"] == "CANCELLED"
    assert result["payment_status"] == "REFUND_INITIATED"


@pytest.mark.asyncio
async def test_refund_auto_approved_within_48h_and_500(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = TicketService(db_session)
    result = await service.create_refund_or_replacement(
        priya.user_id, "ORD-1003", "REFUND", "Damaged pack", ["SKU-COK-004"]
    )
    assert result["success"] is True
    assert result["status"] == "AUTO_APPROVED"


@pytest.mark.asyncio
async def test_refund_human_review_over_500(db_session: AsyncSession):
    vikram = await get_user_by_email(db_session, "vikram@example.com")
    service = TicketService(db_session)
    result = await service.create_refund_or_replacement(
        vikram.user_id, "ORD-1012", "REFUND", "Wrong items", ["SKU-GRN-002"]
    )
    assert result["success"] is True
    assert result["status"] == "PENDING_HUMAN_REVIEW"


@pytest.mark.asyncio
async def test_refund_human_review_outside_48h(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = TicketService(db_session)
    result = await service.create_refund_or_replacement(
        priya.user_id, "ORD-1004", "REFUND", "Stale taste", ["SKU-GRN-001"]
    )
    assert result["success"] is True
    assert result["status"] == "PENDING_HUMAN_REVIEW"


@pytest.mark.asyncio
async def test_refund_blocked_for_undelivered_order(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = TicketService(db_session)
    result = await service.create_refund_or_replacement(
        priya.user_id, "ORD-1001", "REFUND", "Not delivered yet", ["SKU-MKH-001"]
    )
    assert result["success"] is False


@pytest.mark.asyncio
async def test_duplicate_ticket_blocked_by_idempotency(db_session: AsyncSession):
    deepika = await get_user_by_email(db_session, "deepika@example.com")
    service = TicketService(db_session)
    result = await service.create_refund_or_replacement(
        deepika.user_id, "ORD-1019", "REFUND", "Missing bar again", ["SKU-BAR-003"]
    )
    assert result["success"] is False
    assert result["duplicate"] is True
    assert result["ticket_id"] == "TKT-3001"
