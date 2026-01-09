import pytest

from tests.utils.api_client import assert_order_schema, create_order


@pytest.mark.e2e
@pytest.mark.smoke
def test_create_order_happy_path(client, order_payload):
    # End-to-end test hits the live API using BASE_URL.
    response = create_order(client, order_payload)
    assert response.status_code == 201
    payload = response.json()
    assert_order_schema(response)
    assert payload["customer_id"] == order_payload["customer_id"]
    assert payload["items"] == order_payload["items"]
