"""
Risk Timeline API — GET /api/v1/agents/{agent_id}/timeline
Provides chronological risk observability for individual agents.
"""

from fastapi import APIRouter, Query
from typing import Optional

from database.audit_store import get_agent_timeline, get_audit_history, get_audit_stats
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/agents", tags=["Risk Timeline"])


@router.get(
    "/{agent_id}/timeline",
    summary="Agent Risk Timeline",
    description=(
        "Chronological risk timeline for an agent. "
        "Each entry shows timestamp, risk score, decision, confidence, and drift status. "
        "Useful for visualizing behavioral patterns over time."
    )
)
async def agent_timeline(
    agent_id: str,
    limit: int = Query(100, ge=1, le=500, description="Max timeline entries")
):
    """
    Returns a time-ordered risk history for a specific agent.
    Includes drift detection markers and kill-switch events.
    """
    try:
        raw_timeline = get_agent_timeline(agent_id=agent_id, limit=limit)

        # Enrich with trend analysis
        if len(raw_timeline) >= 2:
            scores = [e["risk_score"] for e in raw_timeline]
            avg_risk    = round(sum(scores) / len(scores), 1)
            peak_risk   = max(scores)
            trend       = _compute_trend(scores)
            block_count = sum(1 for e in raw_timeline if e["decision"] == "BLOCK")
            drift_events= sum(1 for e in raw_timeline if e.get("drift_detected"))
        else:
            avg_risk = 0
            peak_risk = 0
            trend = "INSUFFICIENT_DATA"
            block_count = 0
            drift_events = 0

        timeline_entries = [
            {
                "time":          e["timestamp"],
                "risk":          e["risk_score"],
                "decision":      e["decision"],
                "confidence":    e.get("confidence", 0.5),
                "kill_switch":   bool(e.get("kill_switch")),
                "drift_detected": bool(e.get("drift_detected")),
                "drift_score":   float(e.get("drift_score", 0.0)),
            }
            for e in raw_timeline
        ]

        return success_response(data={
            "agent_id":       agent_id,
            "total_events":   len(timeline_entries),
            "avg_risk":       avg_risk,
            "peak_risk":      peak_risk,
            "risk_trend":     trend,
            "block_events":   block_count,
            "drift_events":   drift_events,
            "timeline":       timeline_entries,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/summary",
    summary="All Agents Summary",
    description="Risk summary statistics across all agents."
)
async def agents_summary():
    """Aggregate stats across all monitored agents."""
    try:
        stats = get_audit_stats()
        return success_response(data={
            "total_events":   stats["total"],
            "total_allowed":  stats["allowed"],
            "total_warned":   stats["warned"],
            "total_blocked":  stats["blocked"],
            "avg_risk_score": stats["avg_risk"],
            "top_agents":     stats.get("top_agents", []),
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


def _compute_trend(scores: list) -> str:
    """Compute simple linear trend from a list of scores."""
    if len(scores) < 3:
        return "STABLE"
    n = len(scores)
    first_half_avg = sum(scores[:n // 2]) / (n // 2)
    second_half_avg = sum(scores[n // 2:]) / (n - n // 2)
    delta = second_half_avg - first_half_avg
    if delta > 10:
        return "ESCALATING"
    elif delta < -10:
        return "IMPROVING"
    else:
        return "STABLE"
