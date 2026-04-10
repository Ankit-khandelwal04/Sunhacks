"""
Log Service — CRUD operations for agent action logs.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.log import AgentLog
from app.schemas.log_schema import LogCreate

logger = get_logger(__name__)


def create_log(db: Session, payload: LogCreate) -> AgentLog:
    """Persist a new agent log entry."""
    log_entry = AgentLog(
        agent_id=payload.agent_id,
        timestamp=datetime.now(timezone.utc),
        action=payload.action,
        tool=payload.tool,
        input=payload.input,
        output=payload.output,
        tokens_used=payload.tokens_used,
        status=payload.status,
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    logger.info("Created log %s for agent %s", log_entry.id, log_entry.agent_id)
    return log_entry


def get_logs(
    db: Session,
    agent_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[int, list[AgentLog]]:
    """Return paginated logs, optionally filtered by agent_id."""
    query = db.query(AgentLog)
    if agent_id:
        query = query.filter(AgentLog.agent_id == agent_id)
    total = query.count()
    logs = query.order_by(desc(AgentLog.timestamp)).offset(skip).limit(limit).all()
    return total, logs


def get_log_by_id(db: Session, log_id: str) -> Optional[AgentLog]:
    """Fetch a single log entry by ID."""
    return db.query(AgentLog).filter(AgentLog.id == log_id).first()
