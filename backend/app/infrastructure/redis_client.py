"""Async Redis client singleton."""

# 1st party imports
from typing import Optional

# 3rd party imports
from redis.asyncio import Redis

# local imports
from app.core.config import get_settings

_client: Optional[Redis] = None


async def get_redis() -> Redis:
    """Return the shared async Redis client, initializing it on first call."""
    global _client
    if _client is None:
        _client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    return _client
