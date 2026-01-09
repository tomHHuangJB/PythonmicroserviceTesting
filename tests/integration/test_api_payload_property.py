import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tests.utils.api_client import create_order

@pytest.mark.integration
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(qty=st.integers(max_value=0))
def test_create_order_invalid_qty_property(app_client, order_payload, qty):
    client, _SessionLocal = app_client
    payload = {**order_payload, "items": [{"sku": "sku-1", "qty": qty}]}

    response = create_order(client, payload)
    assert response.status_code == 400


@pytest.mark.integration
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(customer_id=st.text().filter(lambda s: s.strip() == ""))
def test_create_order_blank_customer_id_property(app_client, order_payload, customer_id):
    client, _SessionLocal = app_client
    payload = {**order_payload, "customer_id": customer_id, "items": [{"sku": "sku-1", "qty": 1}]}

    response = create_order(client, payload)
    assert response.status_code == 400


@pytest.mark.integration
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(customer_id=st.text(min_size=1).filter(lambda s: s.strip() != "" and "\x00" not in s))
def test_create_order_valid_customer_id_property(
    app_client, order_payload, customer_id, inventory_ok
):
    client, _SessionLocal = app_client
    payload = {**order_payload, "customer_id": customer_id, "items": [{"sku": "sku-1", "qty": 1}]}

    response = create_order(client, payload)
    assert response.status_code == 201
