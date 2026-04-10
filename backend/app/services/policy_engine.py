"""
Policy Engine — CRUD + enforcement of governance rules + trust score adjustments.

Enforcement is called by routes (or the risk engine) to check whether
a given agent action should be allowed or blocked.
"""

from __future__ import annotations

import json
from typing import Optional

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.log import AgentLog
from app.models.policy import Policy
from app.schemas.policy_schema import PolicyCreate, PolicyUpdate
from app.services import agent_service
from app.utils.constants import TRUST_POLICY_VIOLATION_PENALTY

logger = get_logger(__name__)


# ── CRUD ──────────────────────────────────────────────────────────

def create_policy(db: Session, payload: PolicyCreate) -> Policy:
    policy = Policy(
        name=payload.name,
        description=payload.description,
        max_api_calls=payload.max_api_calls,
        max_tokens=payload.max_tokens,
        restricted_tools=(
            json.dumps(payload.restricted_tools)
            if payload.restricted_tools
            else None
        ),
        is_active=payload.is_active,
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)
    logger.info("Created policy '%s' (%s)", policy.name, policy.id)
    return policy


def get_policies(
    db: Session, active_only: bool = False, skip: int = 0, limit: int = 50
) -> tuple[int, list[Policy]]:
    query = db.query(Policy)
    if active_only:
        query = query.filter(Policy.is_active.is_(True))
    total = query.count()
    policies = query.order_by(Policy.created_at.desc()).offset(skip).limit(limit).all()
    return total, policies


def get_policy_by_id(db: Session, policy_id: str) -> Optional[Policy]:
    return db.query(Policy).filter(Policy.id == policy_id).first()


def update_policy(db: Session, policy_id: str, payload: PolicyUpdate) -> Optional[Policy]:
    policy = get_policy_by_id(db, policy_id)
    if not policy:
        return None
    update_data = payload.model_dump(exclude_unset=True)
    if "restricted_tools" in update_data and update_data["restricted_tools"] is not None:
        update_data["restricted_tools"] = json.dumps(update_data["restricted_tools"])
    for field, value in update_data.items():
        setattr(policy, field, value)
    db.commit()
    db.refresh(policy)
    return policy


def delete_policy(db: Session, policy_id: str) -> bool:
    policy = get_policy_by_id(db, policy_id)
    if not policy:
        return False
    db.delete(policy)
    db.commit()
    return True


# ── Enforcement ───────────────────────────────────────────────────

def _parse_restricted_tools(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []


def enforce_policies(
    db: Session,
    agent_id: str,
    action: str,
    tool: str | None,
    tokens_used: int,
) -> tuple[bool, str | None]:
    """
    Check all *active* policies against the proposed action.

    Returns ``(allowed, violation_reason)``.
    On violation, decrements the agent's trust score.
    """
    _, active_policies = get_policies(db, active_only=True, limit=200)

    for policy in active_policies:
        # ── Restricted tool check ─────────────────────────
        restricted = _parse_restricted_tools(policy.restricted_tools)
        if tool and tool in restricted:
            reason = (
                f"Policy '{policy.name}': tool '{tool}' is restricted"
            )
            logger.warning("POLICY VIOLATION - %s (agent=%s)", reason, agent_id)
            agent_service.adjust_trust_score(
                db, agent_id, TRUST_POLICY_VIOLATION_PENALTY
            )
            return False, reason

        # ── Max API calls check ───────────────────────────
        if policy.max_api_calls is not None:
            call_count = (
                db.query(AgentLog)
                .filter(AgentLog.agent_id == agent_id)
                .count()
            )
            if call_count >= policy.max_api_calls:
                reason = (
                    f"Policy '{policy.name}': agent exceeded max API calls "
                    f"({call_count}/{policy.max_api_calls})"
                )
                logger.warning("POLICY VIOLATION - %s", reason)
                agent_service.adjust_trust_score(
                    db, agent_id, TRUST_POLICY_VIOLATION_PENALTY
                )
                return False, reason

        # ── Max tokens check ──────────────────────────────
        if policy.max_tokens is not None:
            from sqlalchemy import func

            total_tokens = (
                db.query(func.coalesce(func.sum(AgentLog.tokens_used), 0))
                .filter(AgentLog.agent_id == agent_id)
                .scalar()
            )
            if total_tokens + tokens_used > policy.max_tokens:
                reason = (
                    f"Policy '{policy.name}': agent would exceed token limit "
                    f"({total_tokens}+{tokens_used}/{policy.max_tokens})"
                )
                logger.warning("POLICY VIOLATION - %s", reason)
                agent_service.adjust_trust_score(
                    db, agent_id, TRUST_POLICY_VIOLATION_PENALTY
                )
                return False, reason

    return True, None
