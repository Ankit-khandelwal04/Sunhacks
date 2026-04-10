"""
Lightweight in-memory event bus for real-time WebSocket alerts.

Services call ``emit_alert()`` synchronously; the WebSocket handler
polls ``drain_alerts()`` asynchronously.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List


_alert_buffer: List[Dict[str, Any]] = []
_MAX_BUFFER = 1000


def emit_alert(alert: Dict[str, Any]) -> None:
    """
    Publish an alert event.

    Called from synchronous service code (risk_engine, agent_service, etc.).
    """
    alert.setdefault("emitted_at", datetime.now(timezone.utc).isoformat())
    _alert_buffer.append(alert)
    # Trim oldest events to prevent unbounded growth
    while len(_alert_buffer) > _MAX_BUFFER:
        _alert_buffer.pop(0)


def drain_alerts(since_index: int = 0) -> List[Dict[str, Any]]:
    """Return alerts added after *since_index*."""
    return _alert_buffer[since_index:]


def alert_count() -> int:
    """Current number of buffered alerts."""
    return len(_alert_buffer)
