"""
/logs — Agent action logging endpoints.

POST /logs          → Create a new log entry (enforces kill-switch + policies)
GET  /logs          → List logs (paginated, filterable by agent_id)
GET  /logs/{log_id} → Get a single log entry
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, pagination_params
from app.schemas.log_schema import LogCreate, LogListResponse, LogResponse
from app.services import agent_service, log_service
from app.services.policy_engine import enforce_policies
from app.utils.constants import TRUST_SAFE_ACTION_BONUS

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.post(
    "",
    response_model=LogResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create agent log",
)
def create_log(
    payload: LogCreate,
    db: Session = Depends(get_db),
):
    """
    Record an agent action.

    Before persisting, the endpoint checks:
    1. **Kill-switch** — is the agent blocked?
    2. **Policy enforcement** — does the action violate any active policy?

    On success, the agent's trust score is incremented (+2).
    """
    # Kill-switch guard
    if agent_service.is_agent_blocked(db, payload.agent_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Agent '{payload.agent_id}' is blocked by kill-switch.",
        )

    # Policy guard
    allowed, violation = enforce_policies(
        db,
        agent_id=payload.agent_id,
        action=payload.action,
        tool=payload.tool,
        tokens_used=payload.tokens_used,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Action blocked by governance policy: {violation}",
        )

    # Persist the log
    log_entry = log_service.create_log(db, payload)

    # Update agent activity timestamp
    agent_service.touch_agent_activity(db, payload.agent_id)

    # Trust score: reward safe actions
    agent_service.adjust_trust_score(db, payload.agent_id, TRUST_SAFE_ACTION_BONUS)

    return log_entry


@router.get("", response_model=LogListResponse, summary="List logs")
def list_logs(
    agent_id: str | None = None,
    pagination: dict = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    total, logs = log_service.get_logs(
        db, agent_id=agent_id, **pagination
    )
    return LogListResponse(total=total, logs=logs)


@router.get("/{log_id}", response_model=LogResponse, summary="Get log by ID")
def get_log(log_id: str, db: Session = Depends(get_db)):
    log_entry = log_service.get_log_by_id(db, log_id)
    if not log_entry:
        raise HTTPException(status_code=404, detail="Log not found")
    return log_entry
