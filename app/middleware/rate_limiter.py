# app/middleware/rate_limiter.py

import time
import logging
from typing import Dict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

logger = logging.getLogger(__name__)


class _TokenBucket:
    __slots__ = ("rate", "capacity", "tokens", "last_refill")

    def __init__(self, rate: float, capacity: int):
        self.rate = rate
        self.capacity = capacity
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()

    def consume(self) -> bool:
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_refill = now

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


class RateLimitMiddleware(BaseHTTPMiddleware):

    def __init__(
        self,
        app,
        requests_per_minute: int = 60,
        agent_requests_per_minute: int = 15,
    ):
        super().__init__(app)
        self._global_rate = requests_per_minute / 60.0
        self._global_capacity = requests_per_minute
        self._agent_rate = agent_requests_per_minute / 60.0
        self._agent_capacity = agent_requests_per_minute
        self._buckets: Dict[str, _TokenBucket] = {}
        self._agent_buckets: Dict[str, _TokenBucket] = {}
        self._last_cleanup = time.monotonic()

    def _client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def _cleanup(self):
        now = time.monotonic()
        if now - self._last_cleanup < 300:
            return
        self._last_cleanup = now
        for store in (self._buckets, self._agent_buckets):
            stale = [k for k, v in store.items() if v.tokens >= v.capacity]
            for key in stale:
                del store[key]

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        self._cleanup()

        ip = self._client_ip(request)
        path = request.url.path
        is_agent = "/query" in path and request.method == "POST"

        if is_agent:
            bucket = self._agent_buckets.setdefault(
                ip, _TokenBucket(self._agent_rate, self._agent_capacity)
            )
            if not bucket.consume():
                logger.warning("Agent rate limit exceeded: ip=%s", ip)
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded for agent queries. Please wait before trying again."
                    },
                )

        bucket = self._buckets.setdefault(
            ip, _TokenBucket(self._global_rate, self._global_capacity)
        )
        if not bucket.consume():
            logger.warning("Global rate limit exceeded: ip=%s", ip)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please wait before trying again."
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self._global_capacity)
        return response
