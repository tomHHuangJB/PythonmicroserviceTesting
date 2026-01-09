import importlib
import os

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import text

from tests.utils.auth import build_test_token

# Integration fixtures spin up an in-process FastAPI app with a per-test SQLite
# database and mocked inventory responses via respx.


@pytest.fixture()
def app_client(tmp_path):
    # Use a unique SQLite DB file per test to avoid cross-test leakage.
    database_url = os.getenv("DATABASE_URL")
    if not database_url or database_url.startswith("sqlite"):
        db_path = tmp_path / "test.db"
        os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["INVENTORY_URL"] = "http://inventory.test"
    os.environ["RATE_LIMIT_MAX"] = "0"
    os.environ["JWT_SECRET"] = os.getenv("TEST_JWT_SECRET", "test-jwt-secret")
    os.environ["JWT_ISSUER"] = os.getenv("TEST_JWT_ISSUER", "orders-service")
    os.environ["JWT_AUDIENCE"] = os.getenv("TEST_JWT_AUDIENCE", "orders-clients")
    os.environ["JWT_ALGORITHM"] = os.getenv("TEST_JWT_ALGORITHM", "HS256")

    # Reload modules so each test gets a fresh engine + settings.
    from app import config as config_module
    from app import db as db_module
    from app import services as services_module

    importlib.reload(config_module)
    importlib.reload(db_module)
    importlib.reload(services_module)

    from app.services import audit_service as audit_module

    importlib.reload(audit_module)

    from app import main as main_module
    from app.models import Base

    importlib.reload(main_module)

    # Create tables for this test DB.
    Base.metadata.create_all(bind=db_module.engine)
    if db_module.engine.dialect.name == "postgresql":
        with db_module.engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE order_items, audits, orders "
                    "RESTART IDENTITY CASCADE"
                )
            )

    # Use TestClient to run the app in-process.
    with TestClient(main_module.app) as client:
        token = build_test_token(
            secret=os.environ["JWT_SECRET"],
            issuer=os.environ["JWT_ISSUER"],
            audience=os.environ["JWT_AUDIENCE"],
            scopes=["health:read", "orders:read", "orders:write"],
            algorithm=os.environ["JWT_ALGORITHM"],
        )
        client.headers.update({"Authorization": f"Bearer {token}"})
        # Return client + SessionLocal so tests can query directly.
        yield client, db_module.SessionLocal


@pytest.fixture()
def inventory_ok():
    # Default success response for inventory reserve.
    with respx.mock as router:
        router.post("http://inventory.test/reserve").mock(
            return_value=httpx.Response(200, json={"status": "reserved"})
        )
        yield router


@pytest.fixture()
def inventory_out_of_stock():
    # Inventory reports insufficient stock.
    with respx.mock as router:
        router.post("http://inventory.test/reserve").mock(
            return_value=httpx.Response(409, json={"detail": "out of stock"})
        )
        yield router


@pytest.fixture()
def inventory_error():
    # Inventory server error (5xx).
    with respx.mock as router:
        router.post("http://inventory.test/reserve").mock(
            return_value=httpx.Response(500, json={"detail": "inventory error"})
        )
        yield router


@pytest.fixture()
def inventory_timeout():
    # Inventory timeout or network error.
    with respx.mock as router:
        router.post("http://inventory.test/reserve").mock(
            side_effect=httpx.TimeoutException("timeout")
        )
        yield router


@pytest.fixture()
def inventory_network_error():
    # Inventory network error (connection reset, DNS, etc).
    with respx.mock as router:
        router.post("http://inventory.test/reserve").mock(
            side_effect=httpx.NetworkError("network")
        )
        yield router
