import os
import sys
from pathlib import Path

import httpx
import pytest


# Add repo root to sys.path so "app" and "tests" imports work in pytest.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.utils.auth import build_test_token

# Global fixtures shared by unit and e2e tests live here. Integration fixtures
# are in tests/integration/conftest.py to keep test environments isolated.


def _require_base_url() -> str:
    # E2E tests need a real URL; skip if not provided.
    base_url = os.getenv("BASE_URL")
    if not base_url:
        pytest.skip("BASE_URL not set; export BASE_URL to run e2e tests.")
    return base_url.rstrip("/")


def _require_jwt() -> str:
    # E2E tests need a JWT; build one from secret or use a provided token.
    token = os.getenv("TEST_JWT")
    if token:
        return token

    secret = os.getenv("JWT_SECRET")
    issuer = os.getenv("JWT_ISSUER", "orders-service")
    audience = os.getenv("JWT_AUDIENCE", "orders-clients")
    if not secret:
        pytest.skip("JWT_SECRET or TEST_JWT not set; export to run e2e tests.")

    return build_test_token(
        secret=secret,
        issuer=issuer,
        audience=audience,
        scopes=["health:read", "orders:read", "orders:write"],
        algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
    )


@pytest.fixture(scope="session")
def base_url() -> str:
    # Provide a normalized base URL to HTTP clients.
    return _require_base_url()


@pytest.fixture(scope="session")
def client(base_url: str) -> httpx.Client:
    # Shared HTTP client for e2e tests.
    token = _require_jwt()
    timeout = httpx.Timeout(10.0, connect=5.0)
    with httpx.Client(
        base_url=base_url,
        timeout=timeout,
        headers={"Authorization": f"Bearer {token}"},
    ) as session:
        yield session


@pytest.fixture()
def order_payload() -> dict:
    # Reusable order payload for tests; can override customer id via env var.
    return {
        "customer_id": os.getenv("TEST_CUSTOMER_ID", "c123"),
        "items": [{"sku": "sku-1", "qty": 2}, {"sku": "sku-2", "qty": 1}],
    }


@pytest.fixture()
def order_payload_factory(order_payload):
    # Payload factory to customize customer_id or items per test.
    def _factory(customer_id: str | None = None, items: list[dict] | None = None) -> dict:
        payload = {**order_payload}
        if customer_id is not None:
            payload["customer_id"] = customer_id
        if items is not None:
            payload["items"] = items
        return payload

    return _factory
