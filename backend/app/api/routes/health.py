"""Liveness and readiness health check endpoints."""

# 1st party imports
from typing import Dict

# 3rd party imports
from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# local imports
from app.infrastructure.database import get_db
from app.infrastructure.redis_client import get_redis

router = APIRouter()


@router.get("/live")
async def liveness() -> Dict:
    """Liveness probe — returns ok if process is running."""
    return {"status": "ok"}


@router.get("/ready")
async def readiness(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> Dict:
    """
    Readiness probe — checks Redis and PostgreSQL connectivity.

    Args:
        db: Async database session.
        redis: Async Redis client.

    Returns:
        Dict with per-dependency status and overall readiness status.
    """
    checks: Dict[str, str] = {}
    try:
        await redis.ping()
        checks["redis"] = "ok"
    except Exception as exc:
        checks["redis"] = f"error: {exc}"
    try:
        await db.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as exc:
        checks["postgres"] = f"error: {exc}"
    overall = "ok" if all(v == "ok" for v in checks.values()) else "degraded"
    return {"status": overall, **checks}
