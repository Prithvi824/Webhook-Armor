"""GET /ws — WebSocket endpoint for real-time event status streaming."""

# 3rd party imports
import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

# local imports
from app.websocket.manager import get_ws_manager

# create router and logger instances
router = APIRouter()
log = structlog.get_logger()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """
    Accept WebSocket connections and stream live event updates.

    Messages are buffered and flushed every 100ms to all connected clients.
    Dead connections are cleaned up automatically on the next flush.

    Args:
        websocket: Incoming WebSocket connection.
    """
    manager = get_ws_manager()
    await manager.connect(websocket)
    log.info("ws_client_connected", connections=len(manager._connections))
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        log.info("ws_client_disconnected")
