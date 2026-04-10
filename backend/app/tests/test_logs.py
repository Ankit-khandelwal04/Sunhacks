"""
Tests for the /logs endpoints.
"""

from __future__ import annotations


API = "/api/v1/logs"

SAMPLE_LOG = {
    "agent_id": "A1",
    "action": "web_search",
    "tool": "google_search",
    "input": "latest AI news",
    "output": "Found 10 results",
    "tokens_used": 120,
    "status": "success",
}


def test_create_log(client):
    """POST /logs should return 201 with the persisted log."""
    resp = client.post(API, json=SAMPLE_LOG)
    assert resp.status_code == 201
    data = resp.json()
    assert data["agent_id"] == "A1"
    assert data["action"] == "web_search"
    assert data["tokens_used"] == 120
    assert "id" in data
    assert "timestamp" in data


def test_list_logs_empty(client):
    """GET /logs on a fresh DB should return an empty list."""
    resp = client.get(API)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert data["logs"] == []


def test_list_logs_after_create(client):
    """Creating a log should make it appear in the list."""
    client.post(API, json=SAMPLE_LOG)
    resp = client.get(API)
    data = resp.json()
    assert data["total"] == 1
    assert len(data["logs"]) == 1


def test_filter_logs_by_agent(client):
    """Logs should be filterable by agent_id."""
    client.post(API, json=SAMPLE_LOG)
    client.post(API, json={**SAMPLE_LOG, "agent_id": "B2"})

    resp = client.get(API, params={"agent_id": "A1"})
    data = resp.json()
    assert data["total"] == 1
    assert data["logs"][0]["agent_id"] == "A1"


def test_get_log_by_id(client):
    """GET /logs/{id} should return the specific log."""
    create_resp = client.post(API, json=SAMPLE_LOG)
    log_id = create_resp.json()["id"]

    resp = client.get(f"{API}/{log_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == log_id


def test_get_log_not_found(client):
    """GET /logs/{id} with a bad ID should return 404."""
    resp = client.get(f"{API}/nonexistent")
    assert resp.status_code == 404


def test_blocked_agent_cannot_log(client):
    """If an agent is blocked, POST /logs should return 403."""
    # Register and block the agent first
    client.post("/api/v1/agents", json={
        "agent_id": "A1", "name": "Test Agent"
    })
    client.post("/api/v1/agents/A1/block")

    resp = client.post(API, json=SAMPLE_LOG)
    assert resp.status_code == 403
    assert "kill-switch" in resp.json()["detail"].lower()
