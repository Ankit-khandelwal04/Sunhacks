"""
Alerts Routes — v4.0
Real-time alerting over HTTP + webhook management.

Endpoints:
    GET    /api/v1/alerts              — Get stored alerts (filterable)
    POST   /api/v1/alerts/webhook      — Register a webhook URL
    POST   /api/v1/alerts/test         — Send test alert to webhooks
    DELETE /api/v1/alerts/clear        — Clear all alerts
    PATCH  /api/v1/alerts/{alert_id}/read — Mark alert as read
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from app.services.alert_service import (
    get_alerts, mark_read, clear_alerts,
    register_webhook, check_and_trigger_alerts,
)
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/alerts", tags=["Real-Time Alerts (v4)"])


class WebhookRequest(BaseModel):
    url: str


@router.get("", summary="Get All Alerts")
async def list_alerts(
    severity: Optional[str] = None,
    alert_type: Optional[str] = None,
    limit: int = 50,
    unread_only: bool = False,
):
    """
    Retrieve stored governance alerts.

    Filter by:
    - `severity`: INFO | WARNING | CRITICAL
    - `alert_type`: consecutive_blocks | drift_spike | injection_attempt | trust_critical | iam_violation | extreme_risk
    - `unread_only`: true to return only unread alerts
    """
    try:
        result = get_alerts(
            severity=severity,
            alert_type=alert_type,
            limit=limit,
            unread_only=unread_only,
        )
        return success_response(data=result)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.post("/webhook", summary="Register Webhook URL")
async def register(request: WebhookRequest):
    """Register a Slack or any HTTP webhook to receive real-time alert notifications."""
    try:
        if not request.url.startswith("http"):
            return error_response("URL must start with http:// or https://", status_code=400)
        registered = register_webhook(request.url)
        return success_response(data={
            "registered": registered,
            "url": request.url,
            "message": "Webhook registered. Alerts will be POSTed to this URL." if registered else "Already registered.",
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.post("/test", summary="Send Test Alert")
async def send_test():
    """Fire a test CRITICAL alert to verify webhook and WebSocket connectivity."""
    try:
        alerts = check_and_trigger_alerts(
            agent_id="test_agent",
            decision="BLOCK",
            risk_score=95,
            drift_score=30.0,
            drift_detected=True,
            injection_score=90,
            injection_detected=True,
        )
        return success_response(data={
            "message": "Test alert fired",
            "alerts_triggered": len(alerts),
            "alerts": alerts,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.delete("/clear", summary="Clear All Alerts")
async def clear():
    """Clear all stored alerts. Returns count cleared."""
    try:
        count = clear_alerts()
        return success_response(data={"cleared": count, "message": f"{count} alerts cleared."})
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.patch("/{alert_id}/read", summary="Mark Alert as Read")
async def read_alert(alert_id: str):
    """Mark a specific alert as read."""
    try:
        found = mark_read(alert_id)
        if not found:
            return error_response(f"Alert '{alert_id}' not found", status_code=404)
        return success_response(data={"alert_id": alert_id, "read": True})
    except Exception as e:
        return error_response(str(e), status_code=500)
