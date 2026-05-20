"""POST /webhook — primary event ingestion endpoint."""

# 1st party imports
import json
import uuid
from typing import Dict, Optional

# 3rd party imports
import structlog
from pydantic import BaseModel
from redis.asyncio import Redis
from fastapi.responses import JSONResponse
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

# local imports
from app.core.config import get_settings
from app.core.constants import IDEMPOTENCY_KEY_TTL, REDIS_WS_CHANNEL, EventStatus, MetricKey
from app.core.exceptions import IdempotencyError, ReplayError, SignatureError
from app.infrastructure.celery_app import celery_app
from app.infrastructure.database import get_db
from app.infrastructure.redis_client import get_redis
from app.models.models import Event
from app.services.replay_guard import ReplayGuard
from app.services.signature_service import SignatureService

router = APIRouter()
log = structlog.get_logger()


class WebhookPayload(BaseModel):
    """Incoming webhook request body schema."""

    event_id: str
    timestamp: str
    scenario_type: str
    payload: Dict = {}


async def _save_rejected_event(
    db: AsyncSession,
    event_id: str,
    scenario_type: str,
    payload_data: Dict,
    signature_valid: bool,
    failure_reason: str,
) -> None:
    """
    Persist a rejected webhook event so it appears in the dashboard.

    Args:
        db: Async database session.
        event_id: Event identifier (may be generated if body was unparseable).
        scenario_type: Scenario name, or 'unknown' if body could not be parsed.
        payload_data: Event payload dict.
        signature_valid: Whether the HMAC signature passed.
        failure_reason: Human-readable rejection reason.
    """
    event = Event(
        event_id=event_id,
        scenario_type=scenario_type,
        status=EventStatus.FAILED,
        payload=payload_data,
        signature_valid=signature_valid,
        failure_reason=failure_reason,
    )
    db.add(event)
    await db.commit()


@router.post("/webhook")
async def receive_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> JSONResponse:
    """
    Ingest a webhook event: validate → idempotency check → queue → broadcast.

    Always returns HTTP 200 to prevent leaking rejection details to senders.
    Raw body is read BEFORE JSON parsing so HMAC covers original bytes.
    Rejected events (signature/replay/duplicate) are persisted and broadcast
    so the dashboard can display what happened to every delivery attempt.

    Args:
        request: Incoming HTTP request.
        db: Async database session.
        redis: Async Redis client.

    Returns:
        JSON response with status 'ok', always HTTP 200.
    """
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    raw_body = await request.body()  # MUST be first — HMAC is over raw bytes
    signature = request.headers.get("X-Hub-Signature-256", "")
    settings = get_settings()

    # Best-effort parse before validation — needed to populate rejection records.
    # Signature check happens first, but we need parsed fields to write to the DB.
    parsed: Optional[WebhookPayload] = None
    try:
        parsed = WebhookPayload.model_validate_json(raw_body)
    except Exception:
        pass

    try:
        SignatureService(settings.webhook_secret).verify(raw_body, signature)
        # parsed is guaranteed non-None here for valid senders; if body is
        # unparseable after a valid signature, treat as a malformed request.
        if parsed is None:
            log.warning(
                "webhook_rejected", reason="ParseError", detail="Invalid JSON body"
            )
            return JSONResponse(
                content={"status": "ok"},
                headers={"X-Request-ID": request_id},
            )

        ReplayGuard(settings.replay_max_age_seconds).validate(parsed.timestamp)

        # Atomic idempotency claim — SET NX EX (never check-then-set)
        claimed = await redis.set(
            f"idempotency:{parsed.event_id}", "1", nx=True, ex=IDEMPOTENCY_KEY_TTL
        )
        if not claimed:
            raise IdempotencyError(f"Duplicate: {parsed.event_id}")

        event = Event(
            event_id=parsed.event_id,
            scenario_type=parsed.scenario_type,
            status=EventStatus.QUEUED,
            payload=parsed.payload,
            signature_valid=True,
        )
        db.add(event)
        await db.commit()
        await redis.incr(MetricKey.RECEIVED)

        celery_app.send_task(
            "app.tasks.process_event.process_event",
            kwargs={"event_data": parsed.model_dump()},
            queue="events",
        )

        await redis.publish(
            REDIS_WS_CHANNEL,
            json.dumps({"event_id": parsed.event_id, "status": EventStatus.QUEUED, "request_id": request_id}),
        )
        log.info("webhook_queued", event_id=parsed.event_id, request_id=request_id)

    except SignatureError as exc:
        event_id = parsed.event_id if parsed else f"rejected_{uuid.uuid4().hex[:12]}"
        scenario = parsed.scenario_type if parsed else "unknown"
        payload_data = parsed.payload if parsed else {}
        await _save_rejected_event(
            db,
            event_id=event_id,
            scenario_type=scenario,
            payload_data=payload_data,
            signature_valid=False,
            failure_reason=f"SignatureError: {exc}",
        )
        await redis.publish(
            REDIS_WS_CHANNEL,
            json.dumps({"event_id": event_id, "status": EventStatus.FAILED, "failure_reason": str(exc)}),
        )
        await redis.incr(MetricKey.FAILED)
        log.warning("webhook_rejected", reason="SignatureError", event_id=event_id, detail=str(exc))

    except ReplayError as exc:
        # parsed is always non-None here — ReplayGuard runs after successful parse
        await _save_rejected_event(
            db,
            event_id=parsed.event_id,
            scenario_type=parsed.scenario_type,
            payload_data=parsed.payload,
            signature_valid=True,
            failure_reason=f"ReplayError: {exc}",
        )
        await redis.publish(
            REDIS_WS_CHANNEL,
            json.dumps({"event_id": parsed.event_id, "status": EventStatus.FAILED, "failure_reason": str(exc)}),
        )
        await redis.incr(MetricKey.FAILED)
        log.warning("webhook_rejected", reason="ReplayError", event_id=parsed.event_id, detail=str(exc))

    except IdempotencyError as exc:
        # The first delivery already created an Event row — inserting again would
        # violate the unique constraint. Just broadcast the duplicate signal.
        await redis.publish(
            REDIS_WS_CHANNEL,
            json.dumps({"event_id": parsed.event_id, "status": "DUPLICATE", "failure_reason": str(exc)}),
        )
        log.warning("webhook_rejected", reason="IdempotencyError", event_id=parsed.event_id, detail=str(exc))

    return JSONResponse(
        content={"status": "ok"},
        media_type="application/json",
        headers={"X-Request-ID": request_id},
    )
