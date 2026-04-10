"""
/risk — Risk evaluation and history endpoints.

POST /risk/evaluate      → Run the risk engine for an agent
GET  /risk/history       → List past risk assessments
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, pagination_params
from app.schemas.risk_schema import (
    RiskEvaluateRequest,
    RiskEvaluateResponse,
    RiskHistoryResponse,
)
from app.services.risk_engine import evaluate_risk, get_risk_history

router = APIRouter(prefix="/risk", tags=["Risk"])


@router.post(
    "/evaluate",
    response_model=RiskEvaluateResponse,
    summary="Evaluate agent risk",
)
def evaluate(
    payload: RiskEvaluateRequest,
    db: Session = Depends(get_db),
):
    """
    Analyse recent activity for the given agent and return a risk score.

    If the score exceeds the configured threshold **and** the kill-switch
    is enabled, the agent is automatically blocked.
    """
    result = evaluate_risk(db, payload.agent_id, payload.window_minutes)
    return RiskEvaluateResponse(**result)


@router.get(
    "/history",
    response_model=RiskHistoryResponse,
    summary="Risk assessment history",
)
def history(
    agent_id: str | None = None,
    pagination: dict = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    total, assessments = get_risk_history(db, agent_id=agent_id, **pagination)
    return RiskHistoryResponse(total=total, assessments=assessments)
