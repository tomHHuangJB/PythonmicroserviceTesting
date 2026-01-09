import pytest
from tests.utils.api_client import create_order, get_order


@pytest.mark.integration
def test_create_order_out_of_stock(app_client, order_payload, inventory_out_of_stock):
    client, _SessionLocal = app_client

    response = create_order(client, order_payload)
    assert response.status_code == 409
    assert response.json()["detail"]


@pytest.mark.integration
def test_create_order_inventory_error(app_client, order_payload, inventory_error):
    client, _SessionLocal = app_client

    response = create_order(client, order_payload)
    assert response.status_code == 502
    assert response.json()["detail"]


@pytest.mark.integration
def test_get_order_not_found(app_client):
    client, _SessionLocal = app_client
    response = get_order(client, 99999)
    assert response.status_code == 404
    assert response.json()["detail"] == "order not found"


@pytest.mark.integration
def test_create_order_invalid_qty(app_client, order_payload):
    client, _SessionLocal = app_client
    payload = {**order_payload, "items": [{"sku": "sku-1", "qty": 0}]}

    response = create_order(client, payload)
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.integration
def test_create_order_blank_customer_id(app_client, order_payload):
    client, _SessionLocal = app_client
    payload = {**order_payload, "customer_id": "   "}

    response = create_order(client, payload)
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.integration
def test_create_order_empty_items(app_client, order_payload):
    client, _SessionLocal = app_client
    payload = {**order_payload, "items": []}

    response = create_order(client, payload)
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.integration
def test_create_order_empty_sku(app_client, order_payload):
    client, _SessionLocal = app_client
    payload = {**order_payload, "items": [{"sku": "", "qty": 1}]}

    response = create_order(client, payload)
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.integration
def test_get_order_invalid_id_type(app_client):
    client, _SessionLocal = app_client
    response = client.get("/v1/orders/not-an-int")
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.integration
def test_create_order_missing_bearer_token(app_client, order_payload):
    client, _SessionLocal = app_client
    original_auth = client.headers.pop("Authorization", None)
    try:
        response = create_order(client, order_payload)
    finally:
        if original_auth is not None:
            client.headers["Authorization"] = original_auth
    assert response.status_code == 401
    assert response.json()["detail"] == "missing bearer token"


@pytest.mark.integration
def test_create_order_invalid_bearer_token(app_client, order_payload):
    client, _SessionLocal = app_client
    original_auth = client.headers.get("Authorization")
    client.headers["Authorization"] = "Bearer invalid-token"
    try:
        response = create_order(client, order_payload)
    finally:
        if original_auth is not None:
            client.headers["Authorization"] = original_auth
    assert response.status_code == 401
    assert response.json()["detail"] == "invalid token"


@pytest.mark.integration
def test_health_missing_bearer_token(app_client):
    client, _SessionLocal = app_client
    original_auth = client.headers.pop("Authorization", None)
    try:
        response = client.get("/health")
    finally:
        if original_auth is not None:
            client.headers["Authorization"] = original_auth
    assert response.status_code == 401
    assert response.json()["detail"] == "missing bearer token"
