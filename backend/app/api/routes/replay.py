"""POST /replay — replay dead-lettered events."""

# 1st party imports
import time
from typing import Dict, List

# 3rd party imports
import structlog
from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

# local imports
from app.infrastructure.celery_app import celery_app
from app.infrastructure.database import get_db
from app.infrastructure.redis_client import get_redis
from app.models.models import DeadLetterEvent

router = APIRouter()
log = structlog.get_logger()


@router.post("/{event_id}")
async def replay_one(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> Dict:
    """
    Replay a single dead-lettered event by its event_id.

    Releases the idempotency key BEFORE enqueuing to prevent duplicate rejection.

    Args:
        event_id: The event to replay.
        db: Async database session.
        redis: Async Redis client.

    Returns:
        Dict with replay status and event_id.
    """
    result = await db.execute(
        select(DeadLetterEvent).where(DeadLetterEvent.event_id == event_id)
    )
    dl_event = result.scalar_one_or_none()
    if dl_event is None:
        return {"status": "not_found", "event_id": event_id}

    # Release idempotency key FIRST — otherwise replay is blocked as duplicate
    await redis.delete(f"idempotency:{event_id}")

    event_data = {
        "event_id": event_id,
        "scenario_type": "replay",
        "timestamp": str(int(time.time())),
        "payload": {**dl_event.payload, "simulate_failure": False},
    }
    celery_app.send_task(
        "app.tasks.process_event.process_event",
        kwargs={"event_data": event_data},
        queue="events",
    )

    await db.execute(
        delete(DeadLetterEvent).where(DeadLetterEvent.event_id == event_id)
    )
    await db.commit()
    log.info("event_replayed", event_id=event_id)
    return {"status": "replayed", "event_id": event_id}


@router.post("")
async def replay_all(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> Dict:
    """
    Replay all events currently in the dead-letter queue.

    Args:
        db: Async database session.
        redis: Async Redis client.

    Returns:
        Dict with count of replayed events and their event_ids.
    """
    result = await db.execute(select(DeadLetterEvent))
    dl_events = result.scalars().all()
    replayed = []
    for dl_event in dl_events:
        await redis.delete(f"idempotency:{dl_event.event_id}")
        event_data = {
            "event_id": dl_event.event_id,
            "scenario_type": "replay",
            "timestamp": str(int(time.time())),
            "payload": {**dl_event.payload, "simulate_failure": False},
        }
        celery_app.send_task(
            "app.tasks.process_event.process_event",
            kwargs={"event_data": event_data},
            queue="events",
        )
        replayed.append(dl_event.event_id)
    await db.execute(delete(DeadLetterEvent))
    await db.commit()
    return {"status": "replayed", "count": len(replayed), "event_ids": replayed}
