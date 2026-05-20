"""WebSocket connection manager with 100ms buffered broadcasting."""

# 1st party imports
import asyncio
import json
from typing import Dict, List, Optional

# 3rd party imports
import structlog
from fastapi import WebSocket
from redis.asyncio import Redis

# local imports
from app.core.constants import REDIS_WS_CHANNEL

log = structlog.get_logger()


class WebSocketManager:
    """
    Manages active WebSocket connections and broadcasts batched event updates.

    Messages are buffered and flushed every 100ms to prevent message storms.
    Dead connections are removed automatically on the next flush cycle.
    """

    def __init__(self, flush_interval_ms: int = 100) -> None:
        """
        Initialize manager with configurable flush interval.

        Args:
            flush_interval_ms: How often to flush buffered messages (milliseconds).
        """
        self._pending: List[Dict] = []
        self._connections: List[WebSocket] = []
        self._flush_task: Optional[asyncio.Task] = None
        self._flush_interval = flush_interval_ms / 1000.0

    async def connect(self, websocket: WebSocket) -> None:
        """
        Accept and register a new WebSocket connection.

        Args:
            websocket: Incoming WebSocket to add to the active pool.
        """
        await websocket.accept()
        self._connections.append(websocket)
        if self._flush_task is None or self._flush_task.done():
            self._flush_task = asyncio.create_task(self._flush_loop())

    def disconnect(self, websocket: WebSocket) -> None:
        """
        Remove a WebSocket from the active connection pool.

        Args:
            websocket: The connection to deregister.
        """
        if websocket in self._connections:
            self._connections.remove(websocket)

    async def broadcast(self, message: Dict) -> None:
        """
        Queue a message for the next flush cycle.

        Args:
            message: Dict payload to broadcast to all connected clients.
        """
        self._pending.append(message)

    async def _flush(self) -> None:
        """Send all buffered messages as a single JSON array to every connection."""
        if not self._pending:
            return
        batch = self._pending[:]
        self._pending.clear()
        payload = json.dumps(batch)
        dead = []
        for ws in self._connections[:]:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    async def _flush_loop(self) -> None:
        """Background loop: flush buffered messages at the configured interval."""
        while self._connections:
            await asyncio.sleep(self._flush_interval)
            await self._flush()


_manager: Optional[WebSocketManager] = None


def get_ws_manager() -> WebSocketManager:
    """Return the shared WebSocketManager singleton."""
    global _manager
    if _manager is None:
        _manager = WebSocketManager()
    return _manager


async def start_redis_subscriber(redis_url: str) -> None:
    """
    Subscribe to the Redis ws:events channel and forward messages to local WebSocket connections.

    This runs as a background task inside the uvicorn process only. It is the
    bridge between Redis Pub/Sub (where Celery tasks and routes publish) and the
    in-process WebSocket connection pool. Each uvicorn worker runs its own copy,
    so every connected client receives every event regardless of which worker
    originally handled the webhook.

    Args:
        redis_url: Redis connection URL string.
    """

    client = Redis.from_url(redis_url, decode_responses=True)
    pubsub = client.pubsub()
    await pubsub.subscribe(REDIS_WS_CHANNEL)
    log.info("ws_redis_subscriber_started", channel=REDIS_WS_CHANNEL)
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    await get_ws_manager().broadcast(data)
                except Exception as exc:
                    log.warning("ws_broadcast_error", error=str(exc))
    finally:
        await pubsub.unsubscribe(REDIS_WS_CHANNEL)
        await client.aclose()
