import pytest

from tests.utils.api_client import (
    create_order,
    delete_order,
    list_orders,
    replace_order,
    update_order_status,
)


@pytest.mark.integration
def test_list_orders_returns_created(app_client, order_payload, inventory_ok):
    client, _SessionLocal = app_client
    response = create_order(client, order_payload)
    assert response.status_code == 201

    list_response = list_orders(client, params={"limit": 10, "offset": 0})
    assert list_response.status_code == 200
    payload = list_response.json()
    assert payload["total"] >= 1
    assert any(item["id"] == response.json()["id"] for item in payload["items"])


@pytest.mark.integration
def test_update_order_status_cancel(app_client, order_payload, inventory_ok):
    client, _SessionLocal = app_client
    response = create_order(client, order_payload)
    assert response.status_code == 201
    order_id = response.json()["id"]

    update_response = update_order_status(client, order_id, "CANCELLED")
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "CANCELLED"


@pytest.mark.integration
def test_create_order_idempotency_key(app_client, order_payload, inventory_ok):
    client, _SessionLocal = app_client
    headers = {"Idempotency-Key": "idem-key-123"}

    first = create_order(client, order_payload, headers=headers)
    assert first.status_code == 201
    second = create_order(client, order_payload, headers=headers)
    assert second.status_code == 201
    assert second.json()["id"] == first.json()["id"]


@pytest.mark.integration
def test_replace_order_put(app_client, order_payload, inventory_ok):
    client, _SessionLocal = app_client
    response = create_order(client, order_payload)
    assert response.status_code == 201
    order_id = response.json()["id"]

    new_payload = {
        "customer_id": "c999",
        "items": [{"sku": "sku-3", "qty": 2}],
    }
    replace_response = replace_order(client, order_id, new_payload)
    assert replace_response.status_code == 200
    assert replace_response.json()["customer_id"] == "c999"
    assert replace_response.json()["items"] == new_payload["items"]


@pytest.mark.integration
def test_delete_order_cancel(app_client, order_payload, inventory_ok):
    client, _SessionLocal = app_client
    response = create_order(client, order_payload)
    assert response.status_code == 201
    order_id = response.json()["id"]

    delete_response = delete_order(client, order_id)
    assert delete_response.status_code == 200
    assert delete_response.json()["status"] == "CANCELLED"
