"""
Audit Trail Service.

Combines agent logs, risk assessments, and policy/kill-switch state
into a unified, filterable audit history for compliance purposes.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.agent import Agent
from app.models.log import AgentLog
from app.models.risk import RiskAssessment

logger = get_logger(__name__)


def get_audit_history(
    db: Session,
    agent_id: Optional[str] = None,
    min_risk: Optional[float] = None,
    decision: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[int, list[dict]]:
    """
    Build a unified audit trail from logs + risk assessments.

    Each record includes:
    - timestamp, agent_id, action, tool
    - risk_score (from latest assessment at the time)
    - decision (ALLOW / BLOCK / DENY)
    - policy_triggered (bool)
    - kill_switch (bool — current blocked state)

    Supports filtering by agent_id, min_risk, and decision.
    """
    # Base query
    query = db.query(AgentLog)
    if agent_id:
        query = query.filter(AgentLog.agent_id == agent_id)
    query = query.order_by(desc(AgentLog.timestamp))

    # We fetch more than needed to allow in-memory filtering on enriched data
    raw_logs = query.limit(limit * 3 + skip).all()

    # Cache: agent blocked status and latest risk scores
    _agent_cache: dict[str, bool] = {}
    _risk_cache: dict[str, float] = {}

    def _is_blocked(aid: str) -> bool:
        if aid not in _agent_cache:
            agent = db.query(Agent).filter(Agent.agent_id == aid).first()
            _agent_cache[aid] = agent.is_blocked if agent else False
        return _agent_cache[aid]

    def _latest_risk(aid: str, before_ts) -> float:
        cache_key = f"{aid}"
        if cache_key not in _risk_cache:
            ra = (
                db.query(RiskAssessment)
                .filter(RiskAssessment.agent_id == aid)
                .order_by(desc(RiskAssessment.evaluated_at))
                .first()
            )
            _risk_cache[cache_key] = ra.risk_score if ra else 0.0
        return _risk_cache[cache_key]

    # Build records
    records: list[dict] = []
    for log in raw_logs:
        risk_score = _latest_risk(log.agent_id, log.timestamp)

        if log.status == "blocked":
            dec = "BLOCK"
        elif log.status == "failed":
            dec = "DENY"
        else:
            dec = "ALLOW"

        record = {
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "agent_id": log.agent_id,
            "action": log.action,
            "tool": log.tool,
            "risk_score": round(risk_score, 2),
            "decision": dec,
            "policy_triggered": log.status == "blocked",
            "kill_switch": _is_blocked(log.agent_id),
        }

        # Apply filters
        if min_risk is not None and risk_score < min_risk:
            continue
        if decision is not None and dec != decision.upper():
            continue

        records.append(record)

    total = len(records)
    paginated = records[skip : skip + limit]
    return total, paginated
