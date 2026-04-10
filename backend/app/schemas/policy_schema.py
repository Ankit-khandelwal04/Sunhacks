"""
Pydantic schemas for Governance Policies.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class PolicyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128, examples=["default-policy"])
    description: Optional[str] = Field(None, examples=["Default governance policy"])
    max_api_calls: Optional[int] = Field(None, ge=1, examples=[100])
    max_tokens: Optional[int] = Field(None, ge=1, examples=[50000])
    restricted_tools: Optional[List[str]] = Field(
        None, examples=[["shell_exec", "file_delete"]]
    )
    is_active: bool = Field(True)


class PolicyUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    description: Optional[str] = None
    max_api_calls: Optional[int] = Field(None, ge=1)
    max_tokens: Optional[int] = Field(None, ge=1)
    restricted_tools: Optional[List[str]] = None
    is_active: Optional[bool] = None


class PolicyResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    max_api_calls: Optional[int] = None
    max_tokens: Optional[int] = None
    restricted_tools: Optional[List[str]] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PolicyListResponse(BaseModel):
    total: int
    policies: list[PolicyResponse]
