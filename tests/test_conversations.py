import uuid
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from src.config import settings
from src.db.models import User
from src.services.conversation_service import ConversationService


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
async def test_create_and_list_conversation(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    service = ConversationService(db_session)
    thread_id = f"test-thread-{uuid.uuid4().hex[:8]}"

    await service.ensure_conversation(thread_id, priya.user_id, title="Where is my order?")
    await service.add_message(thread_id, role="user", content="Where is my order?")
    await service.add_message(thread_id, role="assistant", content="Your order is in transit.")

    convos = await service.list_user_conversations(priya.user_id)
    assert any(c.thread_id == thread_id for c in convos)

    messages = await service.get_conversation_messages(thread_id, priya.user_id)
    assert messages is not None
    assert [m.role for m in messages] == ["user", "assistant"]


@pytest.mark.asyncio
async def test_conversation_idor_blocked(db_session: AsyncSession):
    priya = await get_user_by_email(db_session, "priya@example.com")
    rahul = await get_user_by_email(db_session, "rahul@example.com")
    service = ConversationService(db_session)
    thread_id = f"test-idor-{uuid.uuid4().hex[:8]}"

    await service.ensure_conversation(thread_id, priya.user_id, title="Private chat")

    with pytest.raises(PermissionError):
        await service.ensure_conversation(thread_id, rahul.user_id)

    assert await service.get_conversation_messages(thread_id, rahul.user_id) is None
