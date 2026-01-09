import time

import pytest

from app.models import Audit
from tests.utils.api_client import create_order


@pytest.mark.integration
def test_audit_created_after_order(app_client, order_payload, inventory_ok):
    # Inventory reservation succeeds.
    client, SessionLocal = app_client

    # Create an order and capture its ID.
    response = create_order(client, order_payload)
    assert response.status_code == 201
    order_id = response.json()["id"]

    # Background tasks may be slightly delayed; poll briefly.
    session = SessionLocal()
    try:
        for _ in range(5):
            audit = session.query(Audit).filter(Audit.order_id == order_id).first()
            if audit:
                break
            time.sleep(0.1)
        assert audit is not None
        assert audit.action == "ORDER_CREATED"
    finally:
        session.close()


@pytest.mark.integration
def test_event_published_after_order(app_client, order_payload, inventory_ok, monkeypatch):
    client, _SessionLocal = app_client
    published = []

    def fake_publish(event_type: str, payload: dict) -> None:
        published.append((event_type, payload))

    monkeypatch.setattr("app.main.publish_event", fake_publish)

    response = create_order(client, order_payload)
    assert response.status_code == 201
    order_id = response.json()["id"]

    assert len(published) == 1
    event_type, payload = published[0]
    assert event_type == "order.created"
    assert payload["order_id"] == order_id
    assert payload["customer_id"] == order_payload["customer_id"]
