"""
Pydantic schemas for Risk Assessments — Enhanced with Explainability.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ── Request ──────────────────────────────────────────────────────

class RiskEvaluateRequest(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=64, examples=["A1"])
    window_minutes: int = Field(
        30,
        ge=1,
        le=1440,
        description="Look-back window in minutes for evaluation.",
        examples=[30],
    )


# ── Response (Explainable) ───────────────────────────────────────

class RiskEvaluateResponse(BaseModel):
    agent_id: str
    risk_score: float = Field(..., ge=0, le=100)
    level: str  # LOW / MEDIUM / HIGH / CRITICAL
    confidence: float = Field(
        ..., ge=0, le=1, description="Confidence based on triggered factor count"
    )
    reason: str  # Backward-compatible joined string
    reasons: List[str] = Field(
        default_factory=list,
        description="Structured list of all triggered reasons",
    )
    factors: Dict[str, float] = Field(
        default_factory=dict,
        description="Per-factor score contribution breakdown",
    )
    action_taken: Optional[str] = None  # e.g. "blocked" when kill-switch fires


# ── History (persisted data — no explainability fields) ──────────

class RiskHistoryItem(BaseModel):
    id: str
    agent_id: str
    risk_score: float
    level: str
    reason: str
    tokens_total: int
    actions_count: int
    evaluated_at: datetime

    model_config = {"from_attributes": True}


class RiskHistoryResponse(BaseModel):
    total: int
    assessments: list[RiskHistoryItem]
