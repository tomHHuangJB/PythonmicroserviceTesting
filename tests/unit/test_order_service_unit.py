import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, Order
from app.schemas import ItemCreate, OrderCreate
from app.services.exceptions import InventoryOutOfStock
from app.services.order_service import OrderService


class FakeInventoryClient:
    # Simple fake to avoid real HTTP calls in unit tests.
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    async def reserve(self, _items: list[dict]) -> None:
        # Raise a domain error if we want to simulate out-of-stock.
        if self.should_fail:
            raise InventoryOutOfStock("out of stock")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_order_persists_items():
    # Create an in-memory DB for unit test (fast and isolated).
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    db = SessionLocal()
    # Use the fake inventory client so no external calls are made.
    service = OrderService(FakeInventoryClient())
    order_in = OrderCreate(
        customer_id="c123", items=[ItemCreate(sku="sku-1", qty=2)]
    )

    # Call the service and assert DB rows are created.
    order = await service.create_order(db, order_in)
    db.refresh(order)
    assert order.id is not None
    assert order.items[0].sku == "sku-1"
    db.close()


@pytest.mark.unit
@pytest.mark.asyncio
async def test_create_order_inventory_conflict():
    # Same setup, but simulate an inventory failure.
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    db = SessionLocal()
    service = OrderService(FakeInventoryClient(should_fail=True))
    order_in = OrderCreate(
        customer_id="c123", items=[ItemCreate(sku="sku-1", qty=2)]
    )

    # Ensure error is raised and DB is unchanged.
    with pytest.raises(InventoryOutOfStock):
        await service.create_order(db, order_in)

    assert db.query(Order).count() == 0
    db.close()
