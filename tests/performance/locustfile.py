import os

from locust import HttpUser, between, task

from tests.utils.auth import build_test_token


class OrdersUser(HttpUser):
    # Wait time between tasks to simulate user "think time".
    wait_time = between(1, 3)
    # Base URL for load tests; defaults to localhost.
    host = os.getenv("BASE_URL", "http://localhost:8000")
    auth_header = {}

    def on_start(self):
        token = os.getenv("TEST_JWT")
        if not token:
            secret = os.getenv("JWT_SECRET", "test-jwt-secret")
            token = build_test_token(
                secret=secret,
                issuer=os.getenv("JWT_ISSUER", "orders-service"),
                audience=os.getenv("JWT_AUDIENCE", "orders-clients"),
                scopes=["health:read", "orders:read", "orders:write"],
                algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
            )
        self.auth_header = {"Authorization": f"Bearer {token}"}

    @task(2)
    def health(self):
        # Hit health endpoint more frequently.
        self.client.get("/health", name="health", headers=self.auth_header)

    @task(1)
    def create_order(self):
        # Create a small order; keep payload tiny for load tests.
        payload = {
            "customer_id": "load-test",
            "items": [{"sku": "sku-1", "qty": 1}],
        }
        with self.client.post(
            "/v1/orders",
            json=payload,
            name="create_order",
            catch_response=True,
            headers=self.auth_header,
        ) as resp:
            if resp.status_code != 201:
                # Print response text so we can see validation errors quickly.
                resp.failure(f"{resp.status_code} {resp.text}")
