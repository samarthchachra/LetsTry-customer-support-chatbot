import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(15), nullable=True)
    tier = Column(String(20), default="standard", nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    orders = relationship("Order", back_populates="user")
    tickets = relationship("SupportTicket", back_populates="user")
    conversations = relationship("Conversation", back_populates="user")


class Product(Base):
    __tablename__ = "products"

    sku_id = Column(String(20), primary_key=True)
    name = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)
    price_inr = Column(Numeric(10, 2), nullable=False)
    ingredients = Column(Text, nullable=False)
    allergens = Column(Text, nullable=False)
    shelf_life_days = Column(Integer, nullable=False)
    nutrition_json = Column(JSONB, nullable=False)
    is_vegan = Column(Boolean, default=False, nullable=False)
    is_gluten_free = Column(Boolean, default=False, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(String(20), primary_key=True)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    status = Column(String(20), nullable=False)
    total_amount_inr = Column(Numeric(10, 2), nullable=False)
    payment_method = Column(String(10), nullable=False)
    payment_status = Column(String(20), nullable=False)
    shipping_address = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    delivered_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")
    shipment = relationship("Shipment", back_populates="order", uselist=False)
    tickets = relationship("SupportTicket", back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(
        String(20), ForeignKey("orders.order_id"), nullable=False, index=True
    )
    sku_id = Column(String(20), ForeignKey("products.sku_id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price_inr = Column(Numeric(10, 2), nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product")


class Shipment(Base):
    __tablename__ = "shipments"

    shipment_id = Column(String(20), primary_key=True)
    order_id = Column(
        String(20), ForeignKey("orders.order_id"), unique=True, nullable=False
    )
    carrier = Column(String(30), nullable=False)
    awb_number = Column(String(30), nullable=False)
    current_hub = Column(String(100), nullable=False)
    eta = Column(Date, nullable=False)
    last_updated_at = Column(DateTime(timezone=True), nullable=False)
    delay_reason = Column(Text, nullable=True)

    order = relationship("Order", back_populates="shipment")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    ticket_id = Column(String(20), primary_key=True)
    order_id = Column(String(20), ForeignKey("orders.order_id"), nullable=True)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    ticket_type = Column(String(30), nullable=False)
    reason = Column(Text, nullable=False)
    affected_sku_ids = Column(ARRAY(String), nullable=True)
    amount_inr = Column(Numeric(10, 2), nullable=True)
    status = Column(String(30), nullable=False)
    idempotency_key = Column(String(100), unique=True, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    order = relationship("Order", back_populates="tickets")
    user = relationship("User", back_populates="tickets")


class Conversation(Base):
    __tablename__ = "conversations"

    thread_id = Column(String(100), primary_key=True)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True
    )
    title = Column(String(200), nullable=True)
    selected_order_id = Column(
        String(20), ForeignKey("orders.order_id"), nullable=True
    )
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", back_populates="conversations")
    messages = relationship(
        "ConversationMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ConversationMessage.created_at",
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id = Column(
        String(100),
        ForeignKey("conversations.thread_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    intent = Column(String(50), nullable=True)
    metadata_json = Column(JSONB, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    conversation = relationship("Conversation", back_populates="messages")
