"""
Pydantic schemas for Business Impact Reports.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ReportSummary(BaseModel):
    total_agents: int
    active_agents: int
    blocked_agents: int
    total_logs: int
    high_risk_events: int
    critical_risk_events: int
    risk_exposure: str = Field(..., description="Formatted monetary risk exposure")
    risk_exposure_raw: float = Field(..., description="Raw numeric risk exposure")
    top_risks: List[str]
    top_risky_agents: List[str]
    recommendation: str
    avg_trust_score: Optional[float] = None
