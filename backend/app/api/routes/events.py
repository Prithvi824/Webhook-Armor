"""GET /events — paginated event log for the frontend dashboard."""

# 1st party imports
from typing import Dict

# 3rd party imports
from sqlalchemy import desc, func, select
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

# local imports
from app.infrastructure.database import get_db
from app.models.models import DeadLetterEvent, Event

router = APIRouter()


@router.get("")
async def list_events(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> Dict:
    """
    Return a paginated list of events ordered by creation time (newest first).

    Args:
        limit: Maximum number of events to return (1-200).
        offset: Number of events to skip.
        db: Async database session.

    Returns:
        Dict with items list, total count, limit, and offset.
    """
    result = await db.execute(
        select(Event).order_by(desc(Event.created_at)).limit(limit).offset(offset)
    )
    events = result.scalars().all()

    total_result = await db.execute(select(func.count()).select_from(Event))
    total = total_result.scalar() or 0

    return {
        "items": [
            {
                "event_id": e.event_id,
                "scenario_type": e.scenario_type,
                "status": e.status,
                "retry_count": e.retry_count,
                "processing_time_ms": e.processing_time_ms,
                "signature_valid": e.signature_valid,
                "failure_reason": e.failure_reason,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in events
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/dead-letters")
async def list_dead_letters(db: AsyncSession = Depends(get_db)) -> Dict:
    """
    Return all events currently in the dead-letter queue.

    Args:
        db: Async database session.

    Returns:
        Dict with list of dead-lettered events.
    """
    result = await db.execute(
        select(DeadLetterEvent).order_by(desc(DeadLetterEvent.created_at))
    )
    items = result.scalars().all()
    return {
        "items": [
            {
                "event_id": e.event_id,
                "payload": e.payload,
                "failure_reason": e.failure_reason,
                "retry_count": e.retry_count,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in items
        ]
    }
