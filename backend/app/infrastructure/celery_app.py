"""Celery application configured with Redis broker and backend."""

# 3rd party imports
from celery import Celery

# local imports
from app.core.config import get_settings


def _create_celery() -> Celery:
    """Build and return the configured Celery application instance."""
    settings = get_settings()
    app = Celery(
        "event_processor",
        broker=settings.redis_url,
        backend=settings.redis_url,
        include=["app.tasks.process_event"],
    )
    app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_routes={
            "app.tasks.process_event.process_event": {"queue": "events"},
        },
    )
    return app


celery_app = _create_celery()
