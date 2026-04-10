"""
Business Impact Report Service.

Generates an executive-level summary of platform health, risk exposure,
and actionable recommendations.
"""

from __future__ import annotations

from collections import Counter

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.agent import Agent
from app.models.log import AgentLog
from app.models.risk import RiskAssessment
from app.utils.constants import RISK_COST_PER_EVENT

logger = get_logger(__name__)


def generate_summary(db: Session) -> dict:
    """
    Build a business impact report from current data.

    Returns a dict matching ``ReportSummary`` schema.
    """
    # ── Agent counts ──────────────────────────────────────
    total_agents = db.query(Agent).count()
    active_agents = db.query(Agent).filter(Agent.is_active.is_(True)).count()
    blocked_agents = db.query(Agent).filter(Agent.is_blocked.is_(True)).count()

    # ── Log counts ────────────────────────────────────────
    total_logs = db.query(AgentLog).count()

    # ── Risk events ───────────────────────────────────────
    high_risk_events = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.level.in_(["HIGH", "CRITICAL"]))
        .count()
    )
    critical_risk_events = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.level == "CRITICAL")
        .count()
    )

    # ── Financial exposure ────────────────────────────────
    risk_exposure_raw = float(high_risk_events * RISK_COST_PER_EVENT)
    risk_exposure = _format_inr(risk_exposure_raw)

    # ── Top risks (most frequent actions in blocked logs) ─
    blocked_logs = (
        db.query(AgentLog.action)
        .filter(AgentLog.status == "blocked")
        .all()
    )
    action_counter = Counter(row[0] for row in blocked_logs)
    top_risks = [action for action, _ in action_counter.most_common(5)]
    if not top_risks:
        # Fallback: most common actions from high-risk agents
        risky_agent_ids = (
            db.query(RiskAssessment.agent_id)
            .filter(RiskAssessment.level.in_(["HIGH", "CRITICAL"]))
            .distinct()
            .all()
        )
        risky_ids = [r[0] for r in risky_agent_ids]
        if risky_ids:
            risky_logs = (
                db.query(AgentLog.action)
                .filter(AgentLog.agent_id.in_(risky_ids))
                .all()
            )
            action_counter = Counter(row[0] for row in risky_logs)
            top_risks = [action for action, _ in action_counter.most_common(5)]

    # ── Top risky agents ──────────────────────────────────
    risky_agents_query = (
        db.query(
            RiskAssessment.agent_id,
            func.count(RiskAssessment.id).label("cnt"),
        )
        .filter(RiskAssessment.level.in_(["HIGH", "CRITICAL"]))
        .group_by(RiskAssessment.agent_id)
        .order_by(func.count(RiskAssessment.id).desc())
        .limit(5)
        .all()
    )
    top_risky_agents = [row[0] for row in risky_agents_query]

    # ── Average trust score ───────────────────────────────
    avg_trust = db.query(func.avg(Agent.trust_score)).scalar()
    avg_trust_score = round(float(avg_trust), 1) if avg_trust is not None else None

    # ── Recommendation ────────────────────────────────────
    recommendation = _generate_recommendation(
        blocked_agents=blocked_agents,
        high_risk_events=high_risk_events,
        top_risks=top_risks,
        avg_trust_score=avg_trust_score,
    )

    return {
        "total_agents": total_agents,
        "active_agents": active_agents,
        "blocked_agents": blocked_agents,
        "total_logs": total_logs,
        "high_risk_events": high_risk_events,
        "critical_risk_events": critical_risk_events,
        "risk_exposure": risk_exposure,
        "risk_exposure_raw": risk_exposure_raw,
        "top_risks": top_risks,
        "top_risky_agents": top_risky_agents,
        "recommendation": recommendation,
        "avg_trust_score": avg_trust_score,
    }


def _format_inr(amount: float) -> str:
    """Format a number as Indian Rupees with commas."""
    if amount == 0:
        return "Rs.0"
    # Indian numbering: 1,00,000
    s = str(int(amount))
    if len(s) <= 3:
        return f"Rs.{s}"
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while rest:
        parts.append(rest[-2:])
        rest = rest[:-2]
    parts.reverse()
    return f"Rs.{','.join(parts)},{last3}"


def _generate_recommendation(
    blocked_agents: int,
    high_risk_events: int,
    top_risks: list[str],
    avg_trust_score: float | None,
) -> str:
    """Generate a contextual recommendation string."""
    if high_risk_events == 0 and blocked_agents == 0:
        return "System is operating within safe parameters. Continue monitoring."

    parts: list[str] = []

    if blocked_agents > 0:
        parts.append(f"Review {blocked_agents} blocked agent(s) for reinstatement or decommission.")

    if high_risk_events > 5:
        parts.append("Consider tightening governance policies to reduce high-risk events.")

    if top_risks:
        parts.append(f"Top risk patterns: {', '.join(top_risks[:3])}. Add targeted policies.")

    if avg_trust_score is not None and avg_trust_score < 60:
        parts.append("Average trust is low. Audit agent configurations.")

    return " ".join(parts) if parts else "Monitor trends and review policies periodically."
