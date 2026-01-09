import pytest

from tests.utils.api_client import assert_error_schema, create_order


@pytest.mark.integration
def test_create_order_inventory_timeout(app_client, order_payload, inventory_timeout):
    client, _SessionLocal = app_client

    response = create_order(client, order_payload)
    assert response.status_code == 502
    assert_error_schema(response)


@pytest.mark.integration
def test_create_order_inventory_network_error(
    app_client, order_payload, inventory_network_error
):
    client, _SessionLocal = app_client

    response = create_order(client, order_payload)
    assert response.status_code == 502
    assert_error_schema(response)
