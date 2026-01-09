from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Order, OrderItem
from app.schemas import OrderCreate, OrderStatus
from app.services.inventory_client import InventoryClient


class OrderService:
    def __init__(self, inventory_client: InventoryClient) -> None:
        # Dependency-injected client makes testing easy.
        self.inventory_client = inventory_client

    async def create_order(
        self,
        db: Session,
        order_in: OrderCreate,
        idempotency_key: str | None = None,
    ) -> Order:
        if idempotency_key:
            existing = (
                db.query(Order).filter(Order.idempotency_key == idempotency_key).first()
            )
            if existing:
                return existing

        # Reserve inventory before writing to DB.
        await self.inventory_client.reserve(
            [item.model_dump() for item in order_in.items]
        )

        # Build ORM objects from validated input.
        order = Order(
            customer_id=order_in.customer_id,
            status=OrderStatus.created.value,
            idempotency_key=idempotency_key,
        )
        order.items = [OrderItem(sku=item.sku, qty=item.qty) for item in order_in.items]

        # Persist within a single transaction.
        db.add(order)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if idempotency_key:
                existing = (
                    db.query(Order)
                    .filter(Order.idempotency_key == idempotency_key)
                    .first()
                )
                if existing:
                    return existing
            raise
        db.refresh(order)
        return order

    def get_order(self, db: Session, order_id: int) -> Order | None:
        # Simple primary-key lookup.
        return db.query(Order).filter(Order.id == order_id).first()

    def list_orders(
        self,
        db: Session,
        limit: int,
        offset: int,
        status: str | None = None,
        customer_id: str | None = None,
    ) -> tuple[list[Order], int]:
        query = db.query(Order)
        if status:
            query = query.filter(Order.status == status)
        if customer_id:
            query = query.filter(Order.customer_id == customer_id)

        total = query.count()
        items = query.order_by(Order.id).offset(offset).limit(limit).all()
        return items, total

    def update_status(self, db: Session, order_id: int, status: str) -> Order | None:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return None

        if order.status == status:
            return order

        if order.status != OrderStatus.created.value or status != OrderStatus.cancelled.value:
            raise ValueError("invalid status transition")

        order.status = status
        db.add(order)
        db.commit()
        db.refresh(order)
        return order

    async def replace_order(self, db: Session, order_id: int, order_in: OrderCreate) -> Order | None:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            return None

        if order.status != OrderStatus.created.value:
            raise ValueError("invalid status transition")

        # Reserve inventory for the new item set.
        await self.inventory_client.reserve(
            [item.model_dump() for item in order_in.items]
        )

        # Replace fields + items.
        order.customer_id = order_in.customer_id
        order.items = [OrderItem(sku=item.sku, qty=item.qty) for item in order_in.items]
        db.add(order)
        db.commit()
        db.refresh(order)
        return order
