"""Sliding-window rate limiter with Redis support and thread-safe in-memory fallback."""

import logging
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status

from app.core.config import get_settings
from app.core.redis_client import get_redis_client

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def get_client_ip(request: Request) -> str:
    """Resolve client IP safely (first forwarded IP if proxy header is present)."""
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    if forwarded:
        return forwarded[:64]
    if request.client and request.client.host:
        return str(request.client.host)[:64]
    return "unknown"


def get_user_agent(request: Request) -> str:
    """Return bounded User-Agent header for session/audit metadata."""
    return (request.headers.get("User-Agent") or "")[:255]


def reset_in_memory_rate_limits() -> None:
    """Clear in-memory sliding windows (intended for isolated test suites)."""
    with _lock:
        _buckets.clear()


def enforce_rate_limit(
    scope: str,
    identifier: str,
    max_requests: int | None = None,
    window_seconds: int | None = None,
) -> None:
    """Enforce rate limit for (scope, identifier), raising HTTP 429 when exceeded."""
    settings = get_settings()
    limit = max_requests if max_requests is not None else settings.AUTH_RATE_LIMIT_MAX_REQUESTS
    window = window_seconds if window_seconds is not None else settings.AUTH_RATE_LIMIT_WINDOW_SECONDS
    key = f"rl:{scope}:{identifier}"

    # Try Redis atomic counter first for multi-worker consistency.
    redis_client = get_redis_client()
    if redis_client is not None:
        try:
            count = redis_client.incr(key)
            if count == 1:
                redis_client.expire(key, window)
            if count > limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many authentication attempts. Please wait and try again.",
                    headers={"Retry-After": str(window)},
                )
            return
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis rate limit fallback triggered: %s", type(exc).__name__)

    # Thread-safe in-memory sliding-window fallback.
    now = time.monotonic()
    cutoff = now - window
    with _lock:
        bucket = _buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts. Please wait and try again.",
                headers={"Retry-After": str(window)},
            )
        bucket.append(now)
