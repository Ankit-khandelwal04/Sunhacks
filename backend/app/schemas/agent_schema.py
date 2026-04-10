"""
Pydantic schemas for Agents.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=64, examples=["A1"])
    name: str = Field(..., min_length=1, max_length=128, examples=["Research Bot"])
    description: Optional[str] = Field(None, examples=["Autonomous research agent"])


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    is_blocked: Optional[bool] = None


class AgentResponse(BaseModel):
    id: str
    agent_id: str
    name: str
    description: Optional[str] = None
    is_active: bool
    is_blocked: bool
    trust_score: float
    registered_at: datetime
    last_active_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AgentListResponse(BaseModel):
    total: int
    agents: list[AgentResponse]
