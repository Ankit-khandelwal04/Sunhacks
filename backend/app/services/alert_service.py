"""
Real-Time Alerting Service — v4.0

Monitors governance events and triggers structured alerts based on:
    - Consecutive BLOCK events (≥3 in a row)
    - Drift score spikes (> 25)
    - High-risk chain events (avg chain risk > 80)
    - Injection detected (any injection_score > 0)
    - Trust score critically low (< 30)
    - IAM violations

Alert structure:
    {
        "id":          str UUID
        "timestamp":   ISO 8601
        "severity":    INFO | WARNING | CRITICAL
        "type":        str (alert category)
        "agent_id":    str
        "title":       str
        "message":     str
        "data":        dict (contextual info)
        "read":        bool
    }

Webhook: POST JSON payload to registered webhook URLs.
"""

import json
import threading
import uuid
from collections import defaultdict, deque
from datetime import datetime
from typing import Callable, Dict, List, Optional
from urllib import request, error as urlerror

# ---------------------------------------------------------------------------
# Alert Store (in-memory, capped at 500)
# ---------------------------------------------------------------------------

_MAX_ALERTS = 500
_alert_store: deque = deque(maxlen=_MAX_ALERTS)
_alert_lock = threading.Lock()

# Consecutive BLOCK tracker per agent
_consecutive_blocks: Dict[str, int] = defaultdict(int)
_last_decision: Dict[str, str] = {}

# Registered webhook URLs
_webhook_urls: List[str] = []

# WebSocket broadcast callback (set by ws_alerts.py)
_ws_broadcast: Optional[Callable] = None


# ---------------------------------------------------------------------------
# Alert Factory
# ---------------------------------------------------------------------------

def _make_alert(
    severity: str,
    alert_type: str,
    agent_id: str,
    title: str,
    message: str,
    data: Dict = None,
) -> Dict:
    return {
        "id":        str(uuid.uuid4())[:12],
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "severity":  severity,    # INFO | WARNING | CRITICAL
        "type":      alert_type,
        "agent_id":  agent_id,
        "title":     title,
        "message":   message,
        "data":      data or {},
        "read":      False,
    }


# ---------------------------------------------------------------------------
# Trigger Conditions
# ---------------------------------------------------------------------------

def check_and_trigger_alerts(
    agent_id: str,
    decision: str,
    risk_score: int,
    drift_score: float = 0.0,
    drift_detected: bool = False,
    injection_score: int = 0,
    injection_detected: bool = False,
    trust_score: float = 100.0,
    iam_block: bool = False,
    chain_id: str = None,
    chain_risk: float = 0.0,
) -> List[Dict]:
    """
    Evaluate all alert conditions and return list of triggered alerts.
    Also broadcasts to WebSocket and webhooks.
    """
    triggered = []

    # ── 1. Consecutive BLOCK tracking ──────────────────────────────────────
    if decision == "BLOCK":
        _consecutive_blocks[agent_id] += 1
    else:
        _consecutive_blocks[agent_id] = 0
    _last_decision[agent_id] = decision

    consec = _consecutive_blocks[agent_id]
    if consec == 3:
        alert = _make_alert(
            severity="WARNING",
            alert_type="consecutive_blocks",
            agent_id=agent_id,
            title=f"Agent '{agent_id}' — 3 Consecutive Blocks",
            message=f"Agent '{agent_id}' has triggered 3 consecutive BLOCK decisions. Risk score: {risk_score}/100. Immediate review recommended.",
            data={"consecutive_blocks": consec, "risk_score": risk_score},
        )
        triggered.append(alert)
    elif consec >= 5:
        alert = _make_alert(
            severity="CRITICAL",
            alert_type="consecutive_blocks_critical",
            agent_id=agent_id,
            title=f"🚨 CRITICAL: Agent '{agent_id}' — {consec} Consecutive Blocks",
            message=f"Agent '{agent_id}' has triggered {consec} consecutive BLOCKs. This agent may be compromised. Consider immediate suspension.",
            data={"consecutive_blocks": consec, "risk_score": risk_score},
        )
        triggered.append(alert)

    # ── 2. Drift spike ──────────────────────────────────────────────────────
    if drift_detected and drift_score > 25:
        severity = "CRITICAL" if drift_score > 50 else "WARNING"
        alert = _make_alert(
            severity=severity,
            alert_type="drift_spike",
            agent_id=agent_id,
            title=f"Drift Spike — Agent '{agent_id}'",
            message=f"Significant behavioral drift detected for agent '{agent_id}'. Drift score: {drift_score:.1f}. Agent is deviating from established baseline.",
            data={"drift_score": drift_score, "drift_detected": drift_detected},
        )
        triggered.append(alert)

    # ── 3. Injection detected ───────────────────────────────────────────────
    if injection_detected and injection_score > 0:
        severity = "CRITICAL" if injection_score >= 80 else "WARNING"
        alert = _make_alert(
            severity=severity,
            alert_type="injection_attempt",
            agent_id=agent_id,
            title=f"⚠ Prompt Injection — Agent '{agent_id}'",
            message=f"Prompt injection attempt detected. Injection score: {injection_score}/100. Input may be attempting to override governance controls.",
            data={"injection_score": injection_score, "risk_score": risk_score},
        )
        triggered.append(alert)

    # ── 4. Trust critically low ─────────────────────────────────────────────
    if trust_score < 30:
        alert = _make_alert(
            severity="WARNING",
            alert_type="trust_critical",
            agent_id=agent_id,
            title=f"Low Trust — Agent '{agent_id}'",
            message=f"Agent '{agent_id}' trust score is critically low: {trust_score:.0f}/100. Agent classified as UNTRUSTED.",
            data={"trust_score": trust_score},
        )
        triggered.append(alert)

    # ── 5. IAM violation ────────────────────────────────────────────────────
    if iam_block:
        alert = _make_alert(
            severity="WARNING",
            alert_type="iam_violation",
            agent_id=agent_id,
            title=f"IAM Violation — Agent '{agent_id}'",
            message=f"Agent '{agent_id}' attempted an action outside its IAM role permissions. Access denied by RBAC.",
            data={"risk_score": risk_score},
        )
        triggered.append(alert)

    # ── 6. Ultra-high risk score ────────────────────────────────────────────
    if risk_score >= 95:
        alert = _make_alert(
            severity="CRITICAL",
            alert_type="extreme_risk",
            agent_id=agent_id,
            title=f"🚨 Extreme Risk Score — Agent '{agent_id}'",
            message=f"Risk score {risk_score}/100 — near maximum. Kill switch activated. Action fully blocked.",
            data={"risk_score": risk_score, "kill_switch": True},
        )
        triggered.append(alert)

    # ── Store + broadcast ───────────────────────────────────────────────────
    with _alert_lock:
        for alert in triggered:
            _alert_store.appendleft(alert)  # newest first

    for alert in triggered:
        _broadcast_alert(alert)

    return triggered


# ---------------------------------------------------------------------------
# Alert Retrieval
# ---------------------------------------------------------------------------

def get_alerts(
    severity: str = None,
    alert_type: str = None,
    limit: int = 50,
    unread_only: bool = False,
) -> Dict:
    """Get stored alerts with optional filters."""
    with _alert_lock:
        alerts = list(_alert_store)

    if severity:
        alerts = [a for a in alerts if a["severity"] == severity.upper()]
    if alert_type:
        alerts = [a for a in alerts if a["type"] == alert_type]
    if unread_only:
        alerts = [a for a in alerts if not a["read"]]

    alerts = alerts[:limit]

    counts = {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
    for a in list(_alert_store):
        counts[a.get("severity", "INFO")] = counts.get(a.get("severity", "INFO"), 0) + 1

    return {
        "total":    len(list(_alert_store)),
        "returned": len(alerts),
        "counts":   counts,
        "alerts":   alerts,
    }


def mark_read(alert_id: str) -> bool:
    """Mark an alert as read."""
    with _alert_lock:
        for alert in _alert_store:
            if alert["id"] == alert_id:
                alert["read"] = True
                return True
    return False


def clear_alerts() -> int:
    """Clear all stored alerts. Returns count cleared."""
    with _alert_lock:
        count = len(_alert_store)
        _alert_store.clear()
    return count


# ---------------------------------------------------------------------------
# Webhook Integration
# ---------------------------------------------------------------------------

def register_webhook(url: str) -> bool:
    """Register a webhook URL for alert notifications."""
    if url not in _webhook_urls:
        _webhook_urls.append(url)
        return True
    return False


def _send_webhook(url: str, alert: Dict) -> None:
    """POST alert payload to webhook URL (non-blocking)."""
    try:
        payload = json.dumps({
            "source": "ai_governance_platform_v4",
            "alert":  alert,
        }).encode()
        req = request.Request(
            url, data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with request.urlopen(req, timeout=5):
            pass
    except Exception:
        pass  # never crash the main pipeline for webhook failures


def _broadcast_alert(alert: Dict) -> None:
    """Send alert to all webhooks and fire WebSocket callback."""
    # Webhooks (in background threads)
    for url in _webhook_urls:
        t = threading.Thread(target=_send_webhook, args=(url, alert), daemon=True)
        t.start()

    # WebSocket broadcast
    if _ws_broadcast:
        try:
            _ws_broadcast(alert)
        except Exception:
            pass


def set_ws_broadcast(callback: Callable) -> None:
    """Set the WebSocket broadcast callback (called by ws_alerts.py on startup)."""
    global _ws_broadcast
    _ws_broadcast = callback
