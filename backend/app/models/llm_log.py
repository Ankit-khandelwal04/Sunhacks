"""
LLM Log ORM model.

Stores comprehensive logging of all LLM interactions for observability,
debugging, and compliance tracking.

Validates: Requirements 1.1, 1.6
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LLMLog(Base):
    """
    Comprehensive logging of all LLM interactions.
    
    Tracks:
    - Request/response data (prompt, response, model)
    - Performance metrics (response_time_ms, tokens_used)
    - Reliability metrics (success, error_type, retry_count, cache_hit)
    - Circuit breaker state at call time
    - Governance decision context (decision, risk_score)
    - Correlation IDs (session_id, chain_id)
    
    Indexes:
    - timestamp: For time-range queries
    - agent_id: For per-agent filtering
    - success: For error rate analysis
    - session_id: For session correlation
    - chain_id: For multi-agent chain tracking
    """
    
    __tablename__ = "llm_logs"
    
    # Primary key
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    
    # Timestamp
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,  # Index for time-range queries
    )
    
    # Agent identification
    agent_id: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )
    
    # Model information
    model: Mapped[str] = mapped_column(
        String(64), nullable=False
    )
    
    # Request data
    prompt_text: Mapped[str] = mapped_column(
        Text, nullable=False
    )
    prompt_length: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    
    # Response data
    response_text: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    
    # Performance metrics
    response_time_ms: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    tokens_used: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    
    # Success/failure tracking
    success: Mapped[bool] = mapped_column(
        Boolean, nullable=False, index=True
    )
    error_type: Mapped[str | None] = mapped_column(
        String(128), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    
    # Reliability metrics
    retry_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    cache_hit: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    fallback_triggered: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    circuit_breaker_state: Mapped[str] = mapped_column(
        String(16), default="CLOSED", nullable=False
    )
    
    # Governance decision context
    decision: Mapped[str | None] = mapped_column(
        String(16), nullable=True
    )
    risk_score: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    
    # Correlation IDs
    session_id: Mapped[str | None] = mapped_column(
        String(64), index=True, nullable=True
    )
    chain_id: Mapped[str | None] = mapped_column(
        String(64), index=True, nullable=True
    )
    
    # Define composite indexes for common query patterns
    __table_args__ = (
        Index('ix_llm_logs_agent_timestamp', 'agent_id', 'timestamp'),
        Index('ix_llm_logs_success_timestamp', 'success', 'timestamp'),
    )
