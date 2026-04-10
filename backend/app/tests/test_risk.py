"""
Tests for the /risk endpoints.
"""

from __future__ import annotations


LOGS_API = "/api/v1/logs"
RISK_API = "/api/v1/risk"

SAMPLE_LOG = {
    "agent_id": "R1",
    "action": "fetch_data",
    "tool": "http_client",
    "input": "https://api.example.com",
    "output": "200 OK",
    "tokens_used": 100,
    "status": "success",
}


def _create_logs(client, count: int = 1, **overrides):
    """Helper to create multiple log entries."""
    payload = {**SAMPLE_LOG, **overrides}
    for _ in range(count):
        client.post(LOGS_API, json=payload)


def test_evaluate_low_risk(client):
    """A single action should produce a LOW risk score."""
    _create_logs(client, count=1)
    resp = client.post(
        f"{RISK_API}/evaluate",
        json={"agent_id": "R1", "window_minutes": 60},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["level"] == "LOW"
    assert data["risk_score"] <= 40


def test_evaluate_repeated_actions(client):
    """Many repeated actions should raise the risk score."""
    _create_logs(client, count=15, action="same_action")
    resp = client.post(
        f"{RISK_API}/evaluate",
        json={"agent_id": "R1", "window_minutes": 60},
    )
    data = resp.json()
    assert data["risk_score"] > 0
    assert "Repeated" in data["reason"] or "spike" in data["reason"].lower()


def test_risk_history_empty(client):
    """History should be empty initially."""
    resp = client.get(f"{RISK_API}/history")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0


def test_risk_history_after_evaluation(client):
    """After an evaluation, history should contain one entry."""
    _create_logs(client, count=3)
    client.post(
        f"{RISK_API}/evaluate",
        json={"agent_id": "R1", "window_minutes": 60},
    )
    resp = client.get(f"{RISK_API}/history", params={"agent_id": "R1"})
    data = resp.json()
    assert data["total"] == 1
    assert data["assessments"][0]["agent_id"] == "R1"
