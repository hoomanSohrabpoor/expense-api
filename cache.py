"""Optional Redis cache.

The cache only speeds things up; the database is always the source of truth.
If REDIS_URL is empty, or Redis is down, every method quietly does nothing
and the app keeps working directly from the database.
"""

import json
import logging

import redis

from config import CACHE_TTL_SECONDS, REDIS_URL

logger = logging.getLogger(__name__)

# Keys include the user ID, so one user's cached data is never served to another user.


def expense_list_key(user_id: int) -> str:
    return f"users:{user_id}:expenses"


def expense_key(user_id: int, expense_id: int) -> str:
    return f"users:{user_id}:expenses:{expense_id}"


class Cache:
    def __init__(self, client, ttl_seconds: int):
        self.client = client
        self.ttl_seconds = ttl_seconds

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def get(self, key: str):
        if not self.enabled:
            return None
        try:
            value = self.client.get(key)
        except redis.RedisError as error:
            logger.warning("Cache read failed for %s: %s", key, error)
            return None
        return json.loads(value) if value is not None else None

    def set(self, key: str, value) -> None:
        if not self.enabled:
            return
        try:
            self.client.setex(key, self.ttl_seconds, json.dumps(value))
        except redis.RedisError as error:
            logger.warning("Cache write failed for %s: %s", key, error)

    def delete(self, *keys: str) -> None:
        if not self.enabled:
            return
        try:
            self.client.delete(*keys)
        except redis.RedisError as error:
            logger.warning("Cache delete failed for %s: %s", keys, error)

    def status(self) -> str:
        """Return "ok", "disabled", or "unavailable" for the health check."""
        if not self.enabled:
            return "disabled"
        try:
            self.client.ping()
        except redis.RedisError:
            return "unavailable"
        return "ok"


def _create_client():
    if not REDIS_URL:
        return None
    # Short timeouts, so a missing Redis slows a request by at most about a second.
    return redis.Redis.from_url(
        REDIS_URL, decode_responses=True, socket_connect_timeout=1, socket_timeout=1
    )


cache = Cache(_create_client(), CACHE_TTL_SECONDS)


def get_cache() -> Cache:
    """FastAPI dependency. Tests replace it through app.dependency_overrides."""
    return cache
