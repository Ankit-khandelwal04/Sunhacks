"""
Standardized API response helper.
Every endpoint wraps its payload through this module.
"""

from datetime import datetime
from typing import Any, Optional
from fastapi.responses import JSONResponse

from app.models.schemas import APIResponse, Meta


def success_response(
    data: Any,
    request_id: Optional[str] = None,
    status_code: int = 200
) -> JSONResponse:
    """Return a standardized success JSON response."""
    payload = APIResponse(
        status="success",
        data=data,
        meta=Meta(
            timestamp=datetime.utcnow().isoformat() + "Z",
            version="2.0.0",
            request_id=request_id
        )
    )
    return JSONResponse(content=payload.model_dump(), status_code=status_code)


def error_response(
    message: str,
    request_id: Optional[str] = None,
    status_code: int = 400
) -> JSONResponse:
    """Return a standardized error JSON response."""
    payload = APIResponse(
        status="error",
        data={"error": message},
        meta=Meta(
            timestamp=datetime.utcnow().isoformat() + "Z",
            version="2.0.0",
            request_id=request_id
        )
    )
    return JSONResponse(content=payload.model_dump(), status_code=status_code)
