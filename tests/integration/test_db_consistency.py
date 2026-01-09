import pytest

from app.models import Order
from tests.utils.api_client import create_order


@pytest.mark.integration
def test_no_db_writes_on_inventory_conflict(
    app_client, order_payload, inventory_out_of_stock
):
    # Mock inventory to return out-of-stock.
    client, SessionLocal = app_client

    # API should return 409 and write nothing to DB.
    response = create_order(client, order_payload)
    assert response.status_code == 409

    # Count rows to verify no partial writes.
    session = SessionLocal()
    try:
        count = session.query(Order).count()
    finally:
        session.close()
    assert count == 0
