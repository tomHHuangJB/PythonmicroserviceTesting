from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    # Base class for all ORM models.
    pass


class Order(Base):
    __tablename__ = "orders"

    # Primary key for orders.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # External customer identifier.
    customer_id: Mapped[str] = mapped_column(String, nullable=False)
    # Order status (e.g., CREATED).
    status: Mapped[str] = mapped_column(String, nullable=False, default="CREATED")
    # Optional idempotency key for safe retries.
    idempotency_key: Mapped[str | None] = mapped_column(
        String, unique=True, nullable=True, index=True
    )
    # UTC timestamp of creation.
    # Use timezone-aware UTC timestamps.
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    # Updated timestamp for status changes.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationship to items in the order.
    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    # Relationship to audit records.
    audits: Mapped[list["Audit"]] = relationship(
        "Audit", back_populates="order", cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    # Primary key for order items.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # Foreign key to orders table.
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    # SKU and quantity.
    sku: Mapped[str] = mapped_column(String, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)

    # Back-reference to the parent order.
    order: Mapped[Order] = relationship("Order", back_populates="items")


class Audit(Base):
    __tablename__ = "audits"

    # Primary key for audits.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # Foreign key to orders table.
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    # Action string, e.g. ORDER_CREATED.
    action: Mapped[str] = mapped_column(String, nullable=False)
    # Timestamp for audit event.
    # Use timezone-aware UTC timestamps.
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    # Back-reference to the parent order.
    order: Mapped[Order] = relationship("Order", back_populates="audits")
