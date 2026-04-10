"""
Miscellaneous helper functions.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, List, Optional


def utc_now() -> datetime:
    """Return the current UTC datetime (timezone-aware)."""
    return datetime.now(timezone.utc)


def safe_json_loads(raw: str | None) -> Any:
    """Parse a JSON string, returning None on failure."""
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None


def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """Clamp *value* between *lo* and *hi*."""
    return max(lo, min(hi, value))


def parse_restricted_tools(raw: str | None) -> List[str]:
    """Convert a JSON-encoded list string to a Python list."""
    result = safe_json_loads(raw)
    if isinstance(result, list):
        return result
    return []
