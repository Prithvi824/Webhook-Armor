# Webhook Event Processing System — Backend

A distributed webhook processing backend that demonstrates production reliability patterns: signature verification, idempotency, retry with exponential backoff, dead-letter queuing, and real-time event streaming via WebSocket.

Built with FastAPI, Celery, Redis, and PostgreSQL.

---

## What It Does

The system receives webhooks, validates them, and processes them asynchronously through a Celery worker queue. Every state change in an event's lifecycle is streamed live to connected frontends via WebSocket.

```
Incoming Webhook
      │
      ▼
 FastAPI (async)
  ├── HMAC signature check
  ├── Replay attack prevention (5-minute timestamp window)
  ├── Redis idempotency lock (SET NX EX 24h)
  └── Enqueue to Celery → publish QUEUED to Redis Pub/Sub
            │
            ▼
    Celery Worker (sync)
      ├── PROCESSING → publish to Pub/Sub
      ├── Success  → COMPLETED → publish to Pub/Sub
      └── Failure  → RETRYING (up to 3x, 2^n backoff) → DEAD_LETTERED
                                        │
                                        ▼
                               Redis Pub/Sub (ws:events)
                                        │
                                        ▼
                              FastAPI WebSocket subscriber
                                        │
                                        ▼
                               All connected frontends
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI (async, Python 3.12) |
| Task queue | Celery with Redis broker |
| Real-time | Redis Pub/Sub → WebSocket |
| Database | PostgreSQL + SQLAlchemy 2.0 |
| Migrations | Alembic |
| Config | Pydantic Settings |
| Logging | structlog (JSON) |
| Containers | Docker + Docker Compose |

---

## Reliability Patterns

**Idempotency** — duplicate deliveries are blocked with a Redis `SET NX EX` on `idempotency:{event_id}`. The check is atomic: there is no window between checking and setting, so two simultaneous deliveries of the same event can never both succeed.

**Replay attack prevention** — every webhook includes a Unix timestamp. The system rejects any request older than 5 minutes, preventing captured requests from being replayed later.

**Signature verification** — HMAC-SHA256 over the raw request body using a shared secret. The signature is computed over raw bytes before JSON parsing so no encoding ambiguity can slip through.

**Retry with exponential backoff** — failed events are retried up to 3 times with a 2^n second delay (2s, 4s, 8s). Celery's `acks_late=True` and `reject_on_worker_lost=True` ensure a task is never silently dropped if a worker crashes mid-execution.

**Dead letter queue** — events that exhaust retries are moved to a dead-letter table and can be replayed individually or in bulk. Before replaying, the idempotency key is deleted first — otherwise the replay would be rejected as a duplicate.

**No 4xx exposure** — signature failures, replay errors, and duplicates all return HTTP 200. This prevents senders from fingerprinting rejection reasons.

**Pub/Sub isolation** — the WebSocket subscriber uses a dedicated Redis connection. Once a Redis connection enters subscribe mode it cannot issue regular commands, so the subscriber and the command client are deliberately kept separate.

---

## Event Lifecycle

```
QUEUED → PROCESSING → COMPLETED
                    ↘ RETRYING (×3, exponential backoff)
                              ↘ DEAD_LETTERED
```

Rejected events (bad signature, replay, duplicate) are broadcast as `FAILED` or `DUPLICATE` and appear in the dashboard. A duplicate delivery does not write a new database row — only the WebSocket broadcast is sent.

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/webhook` | Ingest a webhook event |
| `GET` | `/events` | Paginated event log |
| `GET` | `/events/dead-letters` | All dead-lettered events |
| `POST` | `/replay/{event_id}` | Replay one dead-lettered event |
| `POST` | `/replay` | Replay all dead-lettered events |
| `GET` | `/metrics/summary` | Live counters (received, processed, retried, dead-lettered, failed) |
| `POST` | `/scenarios/start-scenario` | Trigger a simulation scenario |
| `GET` | `/ws` | WebSocket connection for live updates |
| `GET` | `/health` | Health check |

Interactive docs available at `http://localhost:8000/docs` when running locally.

### Simulation Scenarios

Trigger via `POST /scenarios/start-scenario?scenario=<name>`:

| Scenario | What happens |
|---|---|
| `duplicate` | Same event sent twice — second delivery blocked by idempotency |
| `dead_letter` | Event with `simulate_failure=True` — exhausts 3 retries, lands in DLQ |
| `signature_attack` | Invalid HMAC — silently rejected, no 4xx returned |
| `campaign_blast` | 50 concurrent events — exercises the queue under load |

---

## Running Locally

**With Docker (recommended):**

```bash
cp .env.example .env          # copy environment config
docker compose up -d          # starts api, celery-worker, redis
docker compose exec api alembic upgrade head   # run migrations (first time)
```

**Without Docker:**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Requires a running Redis and Postgres matching your .env values
uvicorn app.main:app --reload --port 8000
celery -A app.infrastructure.celery_app worker --loglevel=info -Q events
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in the values:

| Variable | Description |
|---|---|
| `DATABASE_URL` | Async PostgreSQL URL (asyncpg) |
| `SYNC_DATABASE_URL` | Sync PostgreSQL URL (psycopg2, used by Alembic) |
| `REDIS_URL` | Redis connection URL |
| `WEBHOOK_SECRET` | HMAC secret for signature verification (min 32 chars) |
| `WEBHOOK_BASE_URL` | Base URL the scenario service uses to fire webhooks |
| `REPLAY_MAX_AGE_SECONDS` | How old a webhook timestamp can be before rejection |
| `MAX_RETRY_COUNT` | Number of Celery retries before dead-lettering |
| `CORS_ORIGINS` | Allowed frontend origins (JSON array) |

---

## Database Migrations

```bash
# Generate after model changes
alembic revision --autogenerate -m "describe the change"

# Apply
alembic upgrade head

# Roll back one step
alembic downgrade -1
```

Alembic uses `SYNC_DATABASE_URL` — the async `asyncpg` driver does not support Alembic's synchronous migration runner.

---

## Project Structure

```
app/
├── api/routes/        # One file per resource (webhook, events, replay, metrics…)
├── core/              # Settings, enums, custom exceptions
├── infrastructure/    # DB session factory, Redis client, Celery app
├── models/models.py   # SQLAlchemy models: Event, DeadLetterEvent
├── services/          # SignatureService, ReplayGuard, ScenarioService
├── tasks/             # Celery task: process_event
├── websocket/         # WebSocketManager + Redis Pub/Sub subscriber
└── main.py            # App factory, CORS, lifespan, router registration
alembic/               # Migration scripts
docker/                # Dockerfile
docker-compose.yml     # Full local stack
```
