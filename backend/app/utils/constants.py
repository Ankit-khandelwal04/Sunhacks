"""
Application-wide constants.
"""

# Risk levels
RISK_LOW = "LOW"
RISK_MEDIUM = "MEDIUM"
RISK_HIGH = "HIGH"
RISK_CRITICAL = "CRITICAL"

# Log statuses
STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"
STATUS_BLOCKED = "blocked"

# Pagination defaults
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200

# ── Action Severity Mapping ───────────────────────────────────────
# Keywords in action names map to severity values.
# Higher severity = more dangerous operations.

ACTION_SEVERITY_MAP: dict[str, int] = {
    "read": 10,
    "fetch": 10,
    "get": 10,
    "list": 10,
    "search": 10,
    "query": 10,
    "write": 20,
    "create": 20,
    "update": 20,
    "modify": 20,
    "send": 20,
    "compress": 20,
    "upload": 20,
    "post": 20,
    "delete": 40,
    "remove": 40,
    "drop": 40,
    "destroy": 40,
    "kill": 40,
    "purge": 40,
    "wipe": 40,
}

ACTION_SEVERITY_DEFAULT = 15


def get_action_severity(action: str) -> int:
    """
    Derive a severity score for an action name.

    Scans the action string for known keywords and returns the
    highest matching severity (or DEFAULT if no keywords match).
    """
    action_lower = action.lower()
    matched = [
        severity
        for keyword, severity in ACTION_SEVERITY_MAP.items()
        if keyword in action_lower
    ]
    return max(matched) if matched else ACTION_SEVERITY_DEFAULT


# ── Risk Engine Tuning ────────────────────────────────────────────

RISK_COST_PER_EVENT = 30_000  # ₹30,000 per high-risk event (for reports)

# ── Trust Score ───────────────────────────────────────────────────

TRUST_SCORE_MAX = 100.0
TRUST_SCORE_MIN = 0.0
TRUST_SAFE_ACTION_BONUS = 2.0
TRUST_POLICY_VIOLATION_PENALTY = -10.0
TRUST_HIGH_RISK_PENALTY = -15.0
