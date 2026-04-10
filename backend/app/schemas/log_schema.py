"""
Pydantic schemas for Agent Logs.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Request ──────────────────────────────────────────────────
class LogCreate(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=64, examples=["A1"])
    action: str = Field(..., min_length=1, max_length=256, examples=["web_search"])
    tool: Optional[str] = Field(None, max_length=128, examples=["google_search"])
    input: Optional[str] = Field(None, examples=["latest AI news"])
    output: Optional[str] = Field(None, examples=["Found 10 results"])
    tokens_used: int = Field(0, ge=0, examples=[120])
    status: str = Field("success", max_length=32, examples=["success"])


# ── Response ─────────────────────────────────────────────────
class LogResponse(BaseModel):
    id: str
    agent_id: str
    timestamp: datetime
    action: str
    tool: Optional[str] = None
    input: Optional[str] = None
    output: Optional[str] = None
    tokens_used: int
    status: str

    model_config = {"from_attributes": True}


class LogListResponse(BaseModel):
    total: int
    logs: list[LogResponse]
