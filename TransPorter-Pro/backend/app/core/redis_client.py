"""Optional Redis client wrapper with graceful degradation for core CRUD."""

import logging
from typing import Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_redis_client = None


def get_redis_client():
    """Return a Redis client if REDIS_URL is configured and reachable, else None."""
    global _redis_client
    settings = get_settings()
    if not settings.REDIS_URL:
        return None
    if _redis_client is not None:
        return _redis_client
    try:
        import redis

        client = redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
        )
        client.ping()
        _redis_client = client
        return _redis_client
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis unavailable (%s); continuing with database-backed fallback.", exc)
        return None


def safe_redis_set(key: str, value: str, ttl_seconds: int = 300) -> bool:
    """Best-effort cache write that never fails an HTTP request."""
    client = get_redis_client()
    if client is None:
        return False
    try:
        client.setex(key, ttl_seconds, value)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis setex failed for key=%s: %s", key, exc)
        return False


def safe_redis_get(key: str) -> Optional[str]:
    """Best-effort cache read returning None on outage."""
    client = get_redis_client()
    if client is None:
        return None
    try:
        return client.get(key)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Redis get failed for key=%s: %s", key, exc)
        return None
