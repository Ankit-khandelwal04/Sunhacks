"""
Audit Trail API Routes.
GET  /api/v1/audit/history  — Filtered audit history
GET  /api/v1/audit/stats    — Aggregate statistics
"""

from fastapi import APIRouter, Query
from typing import Optional

from database.audit_store import get_audit_history, get_audit_stats
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/audit", tags=["Audit Trail"])


@router.get(
    "/history",
    summary="Retrieve Audit History",
    description=(
        "Returns governance audit log with optional filters. "
        "Each entry includes timestamp, agent, action, decision, risk score, "
        "reasoning, and policy violations."
    )
)
async def audit_history(
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    decision: Optional[str] = Query(None, description="Filter by decision: ALLOW | WARN | BLOCK"),
    min_risk: Optional[int] = Query(None, ge=0, le=100, description="Minimum risk score"),
    max_risk: Optional[int] = Query(None, ge=0, le=100, description="Maximum risk score"),
    limit: int = Query(50, ge=1, le=500, description="Max records to return"),
):
    """
    Filterable audit trail. Example queries:
    - All BLOCK decisions: `?decision=BLOCK`
    - High-risk actions: `?min_risk=70`
    - Specific agent: `?agent_id=agent_1`
    """
    try:
        entries = get_audit_history(
            agent_id=agent_id,
            decision=decision,
            min_risk=min_risk,
            max_risk=max_risk,
            limit=limit,
        )
        return success_response(data={
            "total_returned": len(entries),
            "filters_applied": {
                k: v for k, v in {
                    "agent_id": agent_id,
                    "decision": decision,
                    "min_risk": min_risk,
                    "max_risk": max_risk,
                }.items() if v is not None
            },
            "entries": entries,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/stats",
    summary="Audit Statistics",
    description="Returns aggregate statistics: total requests, decisions breakdown, average risk."
)
async def audit_stats():
    try:
        stats = get_audit_stats()
        return success_response(data=stats)
    except Exception as e:
        return error_response(str(e), status_code=500)
