"""A small in-memory rate limiter.

State lives in this process, which is right for a single instance. When the
service runs as several instances, swap this class for one backed by a shared
store such as Redis. The public interface is deliberately tiny to make that
easy (see docs/ARCHITECTURE.md).
"""

import math
import threading
import time
from collections import deque
from collections.abc import Awaitable, Callable

from fastapi import Request

from app.config import Settings
from app.core.errors import AppError


class SlidingWindowLimiter:
    """Allow at most ``limit`` hits per ``window_seconds`` for each key."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: float) -> float | None:
        """Record one request.

        Returns:
            ``None`` when the request is allowed, otherwise the number of
            seconds to wait before trying again.
        """
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                return window_seconds - (now - hits[0])
            hits.append(now)
            return None

    def prune(self, max_idle_seconds: float) -> None:
        """Forget keys that have been quiet, so memory use stays bounded."""
        now = self._clock()
        with self._lock:
            idle = [
                key
                for key, hits in self._hits.items()
                if not hits or now - hits[-1] >= max_idle_seconds
            ]
            for key in idle:
                del self._hits[key]


def client_id(request: Request) -> str:
    """Identify the caller by network address.

    Behind a reverse proxy, start the server with ``--proxy-headers`` so that
    this is the visitor's address and not the proxy's.
    """
    return request.client.host if request.client else "unknown"


def rate_limited(
    bucket: str, limit_from: Callable[[Settings], int]
) -> Callable[[Request], Awaitable[None]]:
    """Build a FastAPI dependency that enforces a per-minute limit per client."""

    async def dependency(request: Request) -> None:
        settings: Settings = request.app.state.settings
        limiter: SlidingWindowLimiter = request.app.state.limiter
        retry_after = limiter.hit(f"{bucket}:{client_id(request)}", limit_from(settings), 60.0)
        if retry_after is not None:
            raise AppError(
                429,
                "rate_limited",
                "Too many requests. Wait a moment and try again.",
                headers={"Retry-After": str(math.ceil(retry_after))},
            )

    return dependency
