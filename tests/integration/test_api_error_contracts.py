import pytest

from tests.utils.api_client import (
    assert_error_schema,
    create_order,
    get_order,
)


@pytest.mark.integration
def test_create_order_out_of_stock_schema(app_client, order_payload, inventory_out_of_stock):
    client, _SessionLocal = app_client

    response = create_order(client, order_payload)
    assert response.status_code == 409
    assert_error_schema(response)


@pytest.mark.integration
def test_create_order_inventory_error_schema(app_client, order_payload, inventory_error):
    client, _SessionLocal = app_client

    response = create_order(client, order_payload)
    assert response.status_code == 502
    assert_error_schema(response)


@pytest.mark.integration
def test_get_order_not_found_schema(app_client):
    client, _SessionLocal = app_client
    response = get_order(client, 99999)
    assert response.status_code == 404
    assert_error_schema(response)


@pytest.mark.integration
def test_create_order_validation_error_schema(app_client, order_payload):
    client, _SessionLocal = app_client
    payload = {**order_payload, "items": []}

    response = create_order(client, payload)
    assert response.status_code == 400
    assert_error_schema(response)
