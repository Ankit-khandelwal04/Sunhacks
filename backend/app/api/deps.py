"""
Shared FastAPI dependencies used across route modules.
"""

from __future__ import annotations

from typing import Generator

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db  # noqa: F401 — re-export for convenience

# ── Pagination parameters ─────────────────────────────────────────

def pagination_params(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
) -> dict:
    return {"skip": skip, "limit": limit}
