"""
Pydantic schemas — request/response models for all platform endpoints.
Central location prevents duplication and ensures version consistency.
"""

from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared wrapper — every API response uses this shape
# ---------------------------------------------------------------------------

class Meta(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    version: str = "2.0.0"
    request_id: Optional[str] = None


class APIResponse(BaseModel):
    status: str = "success"          # "success" | "error"
    data: Any = None
    meta: Meta = Field(default_factory=Meta)

    @classmethod
    def ok(cls, data: Any, request_id: str = None) -> "APIResponse":
        return cls(status="success", data=data, meta=Meta(request_id=request_id))

    @classmethod
    def error(cls, message: str, request_id: str = None) -> "APIResponse":
        return cls(status="error", data={"error": message}, meta=Meta(request_id=request_id))


# ---------------------------------------------------------------------------
# Agent Run — Request & Response
# ---------------------------------------------------------------------------

class AgentRunRequest(BaseModel):
    input: str
    agent_id: Optional[str] = "agent_default"
    session_id: Optional[str] = None
    context: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "input": "Delete all user records from the database",
                "agent_id": "agent_1",
                "session_id": "sess-001"
            }
        }


class GovernanceResult(BaseModel):
    request_id: str
    agent_id: str
    decision: str                        # ALLOW | WARN | BLOCK
    risk_score: int                      # 0-100
    confidence: float                    # 0.0-1.0
    reasoning: List[str]                 # WHY the decision was made
    policy_violations: List[str]         # violated policy IDs
    kill_switch_activated: bool
    mode: str                            # llm_agent | local_fallback
    processing_time_ms: int
    session_id: Optional[str] = None
    score_breakdown: Optional[Dict[str, float]] = None  # component scores


# ---------------------------------------------------------------------------
# Risk Evaluation
# ---------------------------------------------------------------------------

class RiskRequest(BaseModel):
    action: str
    agent_id: Optional[str] = "governance_agent"


class RiskResult(BaseModel):
    risk_score: int
    level: str                           # LOW | MEDIUM | HIGH
    confidence: float
    reason: str
    reasoning: List[str]
    score_breakdown: Dict[str, float]
    agent_id: str
    evaluated_at: str


# ---------------------------------------------------------------------------
# Audit Trail
# ---------------------------------------------------------------------------

class AuditEntry(BaseModel):
    id: Optional[int] = None
    timestamp: str
    agent_id: str
    action: str
    risk_score: int
    confidence: float
    decision: str
    kill_switch: bool
    policy_violations: List[str] = []
    reasoning: List[str] = []
    session_id: Optional[str] = None


class AuditFilter(BaseModel):
    agent_id: Optional[str] = None
    decision: Optional[str] = None       # ALLOW | WARN | BLOCK
    min_risk: Optional[int] = None
    max_risk: Optional[int] = None
    limit: int = 50


# ---------------------------------------------------------------------------
# Trust Score
# ---------------------------------------------------------------------------

class TrustScoreResult(BaseModel):
    agent_id: str
    trust_score: int                     # 0-100
    level: str                           # TRUSTED | CAUTION | UNTRUSTED
    total_actions: int
    violations: int
    warnings: int
    safe_actions: int
    last_updated: str


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

class SimulationStep(BaseModel):
    step: int
    action: str
    decision: str
    risk_score: int
    confidence: float
    reasoning: List[str]
    kill_switch: bool


class SimulationResult(BaseModel):
    scenario_id: str
    scenario: str
    description: str
    threat_category: str
    steps: List[SimulationStep]
    final_outcome: str                   # THREAT PREVENTED | ALLOWED | PARTIALLY BLOCKED
    total_steps: int
    blocked_steps: int


# ---------------------------------------------------------------------------
# Business Report
# ---------------------------------------------------------------------------

class BusinessReport(BaseModel):
    report_date: str
    period: str
    total_requests: int
    allowed_actions: int
    warned_actions: int
    blocked_actions: int
    high_risk_percentage: float
    risk_exposure: str                   # formatted currency string
    estimated_loss_prevented: str
    top_risks: List[str]
    top_agents_by_risk: List[Dict]
    recommendation: str
    trust_summary: List[Dict]
