# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Layout

Distributed webhook event processing backend: FastAPI (async) → Celery (sync workers) → Redis (broker + pub/sub + idempotency) + PostgreSQL (event log).

```
app/
├── api/routes/        # FastAPI route handlers (one file per resource)
├── core/              # config, constants (enums), exceptions
├── infrastructure/    # database session factory, Redis client, Celery app
├── models/models.py   # SQLAlchemy 2.0 models: Event, DeadLetterEvent
├── services/          # SignatureService, ReplayGuard, ScenarioService
├── tasks/             # Celery task: process_event
├── websocket/         # WebSocketManager + Redis Pub/Sub subscriber
└── main.py            # App factory, lifespan, router registration
alembic/               # migrations
docker-compose.yml     # api + celery-worker + redis
```

## Running the Stack

```bash
# Start backend services (api + celery-worker + redis)
docker compose up -d

# Apply DB migrations (first time or after model changes)
docker compose exec api alembic upgrade head

# Tail logs
docker compose logs -f api celery-worker
```

API at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

## Development Without Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Requires local Redis and Postgres matching .env values
uvicorn app.main:app --reload --port 8000
celery -A app.infrastructure.celery_app worker --loglevel=info -Q events
```

## Database Migrations

```bash
# Generate after model changes
alembic revision --autogenerate -m "describe the change"

# Apply
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

Alembic uses `SYNC_DATABASE_URL` (psycopg2), not the async asyncpg URL.

## Critical Async/Sync Rule

| Context | DB session | Redis client |
|---|---|---|
| FastAPI route handlers | `AsyncSession` via `get_db()` | `redis.asyncio.Redis` via `get_redis()` |
| Celery task body | `Session` (sync) via `_get_sync_session()` | `redis.Redis` (sync) via `_get_sync_redis()` |
| WebSocket subscriber | — | dedicated `redis.asyncio.Redis` pubsub connection |

Never use async clients inside Celery tasks. Never use sync clients in FastAPI routes.

## WebSocket / Real-Time Architecture

All status changes flow through a single Redis Pub/Sub channel (`ws:events`).

- **Publishers:** FastAPI routes and the Celery `process_event` task call `redis.publish("ws:events", json.dumps({...}))`.
- **Subscriber:** `start_redis_subscriber()` in `app/websocket/manager.py` runs as a background `asyncio.Task` per uvicorn process (started in `lifespan` in `main.py`). It forwards every message to `WebSocketManager.broadcast()`.
- **WebSocketManager:** Buffers messages and flushes them to all connected clients every 100ms as a JSON array.

The pubsub connection is dedicated — once `subscribe()` is called, that Redis connection cannot issue regular commands. It must be separate from the client used for `incr`/`set`/`get`.

## Idempotency

Duplicate deliveries are blocked with a Redis `SET NX EX` on `idempotency:{event_id}` (TTL 24h). This is atomic — never check-then-set. Before replaying a dead-lettered event, delete the key first (`redis.delete(...)`) or the replay is rejected as a duplicate.

## Event Lifecycle

```
QUEUED → PROCESSING → COMPLETED
                    ↘ RETRYING (up to max_retry_count, exponential backoff 2^n seconds)
                              ↘ DEAD_LETTERED
```

Rejected webhooks (SignatureError, ReplayError) are written as `status=FAILED` so they appear in the dashboard. IdempotencyError does not write a row (unique constraint) — only broadcasts a `DUPLICATE` WebSocket message.

## Metrics

Counters are defined as `MetricKey(str, Enum)` in `app/core/constants.py`. Inheriting from `str` means members work directly as Redis command arguments without `.value`. The `/metrics/summary` endpoint fetches all five keys with a single `MGET`.

## Scenarios

`POST /scenarios/start-scenario?scenario=<name>` triggers one of four demos:

| Scenario | What it does |
|---|---|
| `duplicate` | Sends same `event_id` twice; second dropped by idempotency |
| `dead_letter` | Sends `simulate_failure=True`; exhausts 3 retries, lands in DLQ |
| `signature_attack` | Sends with bad HMAC; persisted as FAILED, no 4xx exposed |
| `campaign_blast` | Fires 50 concurrent events |

`ScenarioService` uses `settings.webhook_base_url` for the target URL — set to `http://api:8000` inside Docker, `http://localhost:8000` outside.

## Code Conventions

- Import order in every file: `# 1st party` → `# 3rd party` → `# local`
- Every module has a one-line docstring. Every function has a docstring with Args/Returns (≤5 lines).
