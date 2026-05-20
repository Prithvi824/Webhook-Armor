"""FastAPI application factory with lifespan, CORS, and all routers."""

# 1st party imports
import asyncio
import logging
from contextlib import asynccontextmanager

# 3rd party imports
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# local imports
from app.core.config import get_settings
from app.api.routes import (
    events,
    health,
    metrics,
    replay,
    scenarios,
    webhook,
    websocket,
)
from app.websocket.manager import start_redis_subscriber

# get the settings
settings = get_settings()


def configure_logging() -> None:
    """Set up structlog for structured JSON logging."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize resources on startup and clean up on shutdown."""
    configure_logging()
    settings = get_settings()
    subscriber_task = asyncio.create_task(
        start_redis_subscriber(settings.redis_url)
    )
    yield
    subscriber_task.cancel()
    try:
        await subscriber_task
    except asyncio.CancelledError:
        pass


# create the FastAPI app with the defined lifespan
app = FastAPI(
    title="Distributed Event Processing System",
    version="1.0.0",
    root_path="/wizard-armor/api",
    lifespan=lifespan,
)

# add cors middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# include all routers
app.include_router(webhook.router, tags=["Webhook"])
app.include_router(websocket.router, tags=["WebSocket"])
app.include_router(health.router, prefix="/health", tags=["Health"])
app.include_router(replay.router, prefix="/replay", tags=["Replay"])
app.include_router(events.router, prefix="/events", tags=["Events"])
app.include_router(metrics.router, prefix="/metrics", tags=["Metrics"])
app.include_router(scenarios.router, prefix="/scenarios", tags=["Scenarios"])
