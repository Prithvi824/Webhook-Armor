"""Celery task for webhook event processing with retry and dead-letter handling."""

# 1st party imports
import json
import time

# 3rd party imports
import redis as sync_redis
import structlog
from celery import Task
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker

# local imports
from app.core.config import get_settings
from app.core.constants import DEAD_LETTER_QUEUE_KEY, REDIS_WS_CHANNEL, EventStatus, MetricKey
from app.infrastructure.celery_app import celery_app
from app.models.models import DeadLetterEvent, Event

log = structlog.get_logger()


def _get_sync_session():
    """Create a synchronous SQLAlchemy session for use inside Celery tasks."""
    settings = get_settings()
    engine = create_engine(settings.sync_database_url, pool_pre_ping=True)
    return sessionmaker(engine)()


def _get_sync_redis():
    """Create a synchronous Redis client for use inside Celery tasks."""
    return sync_redis.from_url(get_settings().redis_url, decode_responses=True)


@celery_app.task(
    name="app.tasks.process_event.process_event",
    bind=True,
    acks_late=True,
    max_retries=3,
)
def process_event(self: Task, event_data: dict) -> dict:
    """
    Process a single webhook event; retry on failure; dead-letter after max retries.

    Args:
        self: Celery task instance (bound).
        event_data: Dict with event_id, scenario_type, payload, signature_valid.

    Returns:
        Dict with processing outcome (status, event_id).

    Raises:
        ValueError: On simulated failure — triggers Celery retry.
    """
    event_id = event_data["event_id"]
    session = _get_sync_session()
    r = _get_sync_redis()
    start = time.monotonic()

    try:
        session.execute(
            update(Event)
            .where(Event.event_id == event_id)
            .values(status=EventStatus.PROCESSING)
        )
        session.commit()
        r.publish(REDIS_WS_CHANNEL, json.dumps({"event_id": event_id, "status": EventStatus.PROCESSING}))

        if event_data.get("payload", {}).get("simulate_failure"):
            raise ValueError(f"Simulated processing failure for {event_id}")

        elapsed_ms = int((time.monotonic() - start) * 1000)
        session.execute(
            update(Event)
            .where(Event.event_id == event_id)
            .values(status=EventStatus.COMPLETED, processing_time_ms=elapsed_ms)
        )
        session.commit()
        r.incr(MetricKey.PROCESSED)
        r.publish(REDIS_WS_CHANNEL, json.dumps({"event_id": event_id, "status": EventStatus.COMPLETED, "processing_time_ms": elapsed_ms}))
        log.info("event_completed", event_id=event_id, elapsed_ms=elapsed_ms)
        return {"status": "completed", "event_id": event_id}

    except ValueError as exc:
        retry_count = self.request.retries
        settings = get_settings()

        if retry_count >= settings.max_retry_count:
            session.execute(
                update(Event)
                .where(Event.event_id == event_id)
                .values(status=EventStatus.DEAD_LETTERED, failure_reason=str(exc))
            )
            dl_event = DeadLetterEvent(
                event_id=event_id,
                payload=event_data.get("payload", {}),
                failure_reason=str(exc),
                retry_count=retry_count,
            )
            session.add(dl_event)
            session.commit()
            r.lpush(
                DEAD_LETTER_QUEUE_KEY,
                json.dumps({"event_id": event_id, "failure_reason": str(exc)}),
            )
            r.incr(MetricKey.DEAD_LETTERED)
            r.publish(REDIS_WS_CHANNEL, json.dumps({"event_id": event_id, "status": EventStatus.DEAD_LETTERED, "failure_reason": str(exc)}))
            log.error("event_dead_lettered", event_id=event_id, reason=str(exc))
            return {"status": "dead_lettered", "event_id": event_id}

        delay = 2**retry_count
        session.execute(
            update(Event)
            .where(Event.event_id == event_id)
            .values(status=EventStatus.RETRYING, retry_count=retry_count + 1)
        )
        session.commit()
        r.incr(MetricKey.RETRIED)
        r.publish(REDIS_WS_CHANNEL, json.dumps({"event_id": event_id, "status": EventStatus.RETRYING, "retry_count": retry_count + 1, "next_retry_in_seconds": delay}))
        log.warning(
            "event_retrying", event_id=event_id, attempt=retry_count + 1, delay=delay
        )
        raise self.retry(exc=exc, countdown=delay)

    finally:
        session.close()
