"""
Security utilities — API-key validation, JWT helpers, password hashing.

For the hackathon scope we use a simple API-key header approach.
JWT / OAuth2 can be layered on later without touching route code.
"""

from __future__ import annotations

from fastapi import Header, HTTPException, status

from app.core.config import settings

# A simple static key for demonstration; swap with DB-backed keys in prod.
_VALID_API_KEYS = {"demo-api-key-001", "demo-api-key-002"}


async def verify_api_key(x_api_key: str = Header(default=None)) -> str:
    """
    Dependency that validates the ``X-API-Key`` header.

    Returns the key on success; raises 401 on failure.
    """
    if settings.DEBUG and x_api_key is None:
        return "debug-bypass"
    if x_api_key not in _VALID_API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )
    return x_api_key
