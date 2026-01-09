import asyncio
import httpx

from app.services.exceptions import InventoryOutOfStock, InventoryUnavailable


class InventoryClient:
    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        client: httpx.AsyncClient | None = None,
        retry_attempts: int = 2,
        retry_base_delay: float = 0.1,
    ) -> None:
        # Normalize URL so we don't end up with double slashes.
        self.base_url = base_url.rstrip("/")
        # Timeout for network calls to inventory.
        self.timeout = timeout
        # Optional shared client for connection pooling.
        self.client = client
        # Number of retry attempts for retryable errors (not counting first try).
        self.retry_attempts = max(0, retry_attempts)
        # Base delay for exponential backoff (seconds).
        self.retry_base_delay = max(0.0, retry_base_delay)

    async def reserve(self, items: list[dict]) -> None:
        # Call external inventory service to reserve stock.
        url = f"{self.base_url}/reserve"
        attempts = self.retry_attempts + 1
        last_exception: Exception | None = None
        for attempt in range(attempts):
            try:
                if self.client:
                    response = await self.client.post(url, json={"items": items})
                else:
                    # Fallback for tests or one-off usage.
                    async with httpx.AsyncClient(timeout=self.timeout) as client:
                        response = await client.post(url, json={"items": items})
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_exception = exc
                if attempt >= self.retry_attempts:
                    raise InventoryUnavailable("inventory timeout") from exc
                await self._backoff_sleep(attempt)
                continue

            if response.status_code == 200:
                return
            if response.status_code == 409:
                # Inventory indicates out-of-stock for requested items.
                raise InventoryOutOfStock("out of stock")
            if response.status_code >= 500:
                # Retry on server errors, then map to unavailable.
                if attempt >= self.retry_attempts:
                    raise InventoryUnavailable("inventory error")
                await self._backoff_sleep(attempt)
                continue

            # Unexpected status codes are mapped to "unavailable".
            raise InventoryUnavailable(
                f"unexpected inventory response {response.status_code}"
            )

        if last_exception is not None:
            raise InventoryUnavailable("inventory timeout") from last_exception
        raise InventoryUnavailable("inventory error")

    async def _backoff_sleep(self, attempt: int) -> None:
        if self.retry_base_delay <= 0:
            return
        delay = self.retry_base_delay * (2**attempt)
        await asyncio.sleep(delay)
