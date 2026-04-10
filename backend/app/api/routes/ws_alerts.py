"""
WebSocket real-time alert stream.

Connected clients receive JSON alert payloads whenever:
- A risk evaluation scores HIGH or CRITICAL
- An agent is blocked by the kill-switch
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.events import alert_count, drain_alerts

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.websocket("/stream")
async def alert_stream(websocket: WebSocket):
    """
    WebSocket endpoint for real-time alert streaming.

    Connect via: ``ws://localhost:8000/api/v1/alerts/stream``

    The server polls the internal event buffer every second and pushes
    new alert payloads to connected clients.
    """
    await websocket.accept()
    last_index = alert_count()
    try:
        while True:
            new_alerts = drain_alerts(last_index)
            if new_alerts:
                for alert in new_alerts:
                    await websocket.send_json(alert)
                last_index = alert_count()
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    except Exception:
        # Graceful cleanup on unexpected disconnects
        pass
