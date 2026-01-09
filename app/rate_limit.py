import time

from fastapi import HTTPException


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, list[float]] = {}

    def check(self, key: str) -> None:
        now = time.time()
        window_start = now - self.window_seconds
        timestamps = [ts for ts in self._buckets.get(key, []) if ts >= window_start]
        if len(timestamps) >= self.max_requests:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        timestamps.append(now)
        self._buckets[key] = timestamps
