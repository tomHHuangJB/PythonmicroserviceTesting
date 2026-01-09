import pytest

from tests.utils.api_client import (
    assert_order_schema,
    create_order,
    get_order,
)


@pytest.mark.integration
@pytest.mark.contract
def test_create_and_get_order(app_client, order_payload, inventory_ok):
    # Use the test client and stub the inventory service response.
    client, _SessionLocal = app_client

    # Create an order via API.
    response = create_order(client, order_payload)
    assert response.status_code == 201
    payload = response.json()
    # Validate response against a JSON schema.
    assert_order_schema(response)

    # Fetch the same order and check it matches.
    get_response = get_order(client, payload["id"])
    assert get_response.status_code == 200
    assert get_response.json()["id"] == payload["id"]
