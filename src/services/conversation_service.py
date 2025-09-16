import uuid
from datetime import datetime, timezone
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import Conversation, ConversationMessage


class ConversationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def ensure_conversation(
        self,
        thread_id: str,
        user_id: uuid.UUID,
        title: str | None = None,
        selected_order_id: str | None = None,
    ) -> Conversation:
        res = await self.db.execute(
            select(Conversation).where(Conversation.thread_id == thread_id)
        )
        convo = res.scalar_one_or_none()
        if convo is not None:
            if convo.user_id != user_id:
                raise PermissionError("Thread belongs to another user")
            if selected_order_id and not convo.selected_order_id:
                convo.selected_order_id = selected_order_id
            return convo

        convo = Conversation(
            thread_id=thread_id,
            user_id=user_id,
            title=title[:200] if title else None,
            selected_order_id=selected_order_id,
        )
        self.db.add(convo)
        await self.db.flush()
        return convo

    async def add_message(
        self,
        thread_id: str,
        role: str,
        content: str,
        intent: str | None = None,
        metadata_json: dict | None = None,
    ) -> ConversationMessage:
        msg = ConversationMessage(
            thread_id=thread_id,
            role=role,
            content=content,
            intent=intent,
            metadata_json=metadata_json,
        )
        self.db.add(msg)

        res = await self.db.execute(
            select(Conversation).where(Conversation.thread_id == thread_id)
        )
        convo = res.scalar_one_or_none()
        if convo is not None:
            convo.updated_at = datetime.now(timezone.utc)

        await self.db.flush()
        return msg

    async def list_user_conversations(
        self, user_id: uuid.UUID, limit: int = 50
    ) -> list[Conversation]:
        res = await self.db.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(desc(Conversation.updated_at))
            .limit(limit)
        )
        return list(res.scalars().all())

    async def get_conversation_messages(
        self, thread_id: str, user_id: uuid.UUID
    ) -> list[ConversationMessage] | None:
        res = await self.db.execute(
            select(Conversation).where(
                Conversation.thread_id == thread_id,
                Conversation.user_id == user_id,
            )
        )
        if res.scalar_one_or_none() is None:
            return None

        msg_res = await self.db.execute(
            select(ConversationMessage)
            .where(ConversationMessage.thread_id == thread_id)
            .order_by(ConversationMessage.created_at)
        )
        return list(msg_res.scalars().all())
