from tests.utils.schema import validate_schema

# Central HTTP helper functions for both TestClient (integration) and httpx
# (e2e), so tests share the same request/response assertions.


def create_order(client, payload: dict, headers: dict | None = None):
    # Shared helper for POST /orders across TestClient and httpx.
    return client.post("/v1/orders", json=payload, headers=headers)


def get_order(client, order_id: int):
    # Shared helper for GET /orders/{order_id}.
    return client.get(f"/v1/orders/{order_id}")


def list_orders(client, params: dict | None = None):
    # Shared helper for GET /orders list.
    return client.get("/v1/orders", params=params or {})


def update_order_status(client, order_id: int, status: str):
    # Shared helper for PATCH /orders/{order_id}.
    return client.patch(f"/v1/orders/{order_id}", json={"status": status})


def replace_order(client, order_id: int, payload: dict):
    # Shared helper for PUT /orders/{order_id}.
    return client.put(f"/v1/orders/{order_id}", json=payload)


def delete_order(client, order_id: int):
    # Shared helper for DELETE /orders/{order_id}.
    return client.delete(f"/v1/orders/{order_id}")


def assert_order_schema(response) -> None:
    # Validate a success response against the order schema.
    validate_schema(response.json(), "tests/schemas/order_response.json")


def assert_error_schema(response) -> None:
    # Validate an error response against the error schema.
    validate_schema(response.json(), "tests/schemas/error_response.json")
