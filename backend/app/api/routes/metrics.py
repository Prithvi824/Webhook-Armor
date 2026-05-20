"""GET /metrics/summary — event processing counters for the frontend."""

# 3rd party imports
from fastapi import APIRouter, Depends
from redis.asyncio import Redis

# local imports
from app.core.constants import MetricKey
from app.infrastructure.redis_client import get_redis

router = APIRouter()


@router.get("/summary")
async def metrics_summary(redis: Redis = Depends(get_redis)) -> dict:
    """
    Return current event processing counters from Redis.

    Args:
        redis: Async Redis client.

    Returns:
        Dict with received, processed, retried, dead_lettered, failed counts.
    """
    values = await redis.mget([mk.value for mk in MetricKey])
    return {mk.name.lower(): int(v or 0) for mk, v in zip(MetricKey, values)}
