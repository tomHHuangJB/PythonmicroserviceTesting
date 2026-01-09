import httpx
import pytest
import respx

from app.services.inventory_client import InventoryClient


@pytest.mark.unit
@pytest.mark.asyncio
async def test_inventory_client_retries_on_server_error(monkeypatch):
    sleeps = []

    async def fake_sleep(value):
        sleeps.append(value)

    monkeypatch.setattr("app.services.inventory_client.asyncio.sleep", fake_sleep)

    async with httpx.AsyncClient() as client:
        with respx.mock as router:
            route = router.post("http://inventory.test/reserve").mock(
                side_effect=[
                    httpx.Response(500, json={"detail": "error"}),
                    httpx.Response(200, json={"status": "reserved"}),
                ]
            )
            inventory_client = InventoryClient(
                "http://inventory.test",
                client=client,
                retry_attempts=1,
                retry_base_delay=0.01,
            )
            await inventory_client.reserve([{"sku": "sku-1", "qty": 1}])

            assert route.call_count == 2
            assert sleeps == [0.01]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_inventory_client_retries_on_timeout(monkeypatch):
    sleeps = []

    async def fake_sleep(value):
        sleeps.append(value)

    monkeypatch.setattr("app.services.inventory_client.asyncio.sleep", fake_sleep)

    async with httpx.AsyncClient() as client:
        with respx.mock as router:
            route = router.post("http://inventory.test/reserve").mock(
                side_effect=[
                    httpx.TimeoutException("timeout"),
                    httpx.Response(200, json={"status": "reserved"}),
                ]
            )
            inventory_client = InventoryClient(
                "http://inventory.test",
                client=client,
                retry_attempts=1,
                retry_base_delay=0.01,
            )
            await inventory_client.reserve([{"sku": "sku-1", "qty": 1}])

            assert route.call_count == 2
            assert sleeps == [0.01]
