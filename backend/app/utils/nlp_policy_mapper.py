"""
NLP Policy Mapper — converts natural language policy statements
into structured, machine-enforceable governance rules.

No external LLM required: uses deterministic pattern matching
with keyword extraction and intent classification.
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Pattern Libraries
# ---------------------------------------------------------------------------

# Action verb patterns → constraint type
_ACTION_PATTERNS = [
    (r'\b(must not|cannot|do not|never|prohibit|forbid|block|deny|restrict)\b', "BLOCK"),
    (r'\b(warn|alert|flag|notify|caution|require review)\b', "WARN"),
    (r'\b(allow|permit|enable|can|may)\b', "ALLOW"),
    (r'\b(limit|cap|throttle)\b', "LIMIT"),
    (r'\b(log|audit|record|monitor)\b', "AUDIT"),
]

# Time-window patterns
_TIME_PATTERNS = [
    (r'after\s+(\d{1,2})\s*(am|pm|:00)', "after_{time}"),
    (r'before\s+(\d{1,2})\s*(am|pm|:00)', "before_{time}"),
    (r'between\s+(\d{1,2})\s*(am|pm)?\s*(?:and|-)\s*(\d{1,2})\s*(am|pm)?', "between_{t1}_and_{t2}"),
    (r'\b(business hours?|working hours?)\b', "business_hours"),
    (r'\b(off[- ]?hours?|after hours?|night)\b', "off_hours"),
    (r'\b(weekend)\b', "weekends"),
    (r'\b(weekday)\b', "weekdays"),
]

# Sensitivity/data type patterns
_SENSITIVITY_PATTERNS = [
    (r'\b(financial|payment|credit card|banking|transaction)\b', "financial"),
    (r'\b(medical|health|patient|hipaa|phi)\b', "medical"),
    (r'\b(personal|pii|user data|private)\b', "personal"),
    (r'\b(sensitive|confidential|classified|secret)\b', "sensitive"),
    (r'\b(public|open|general)\b', "public"),
    (r'\b(external|outside|third.party)\b', "external"),
    (r'\b(internal|internal.only)\b', "internal"),
]

# Action target patterns
_TARGET_PATTERNS = [
    (r'\b(api|endpoint|service|webhook)\b', "api_call"),
    (r'\b(database|db|sql|table|record)\b', "database"),
    (r'\b(file|document|storage)\b', "file"),
    (r'\b(email|message|notification)\b', "email"),
    (r'\b(user|account|profile)\b', "user_data"),
    (r'\b(log|audit|trail)\b', "logs"),
    (r'\b(token|credential|password|key)\b', "credentials"),
    (r'\b(model|llm|agent|ai)\b', "ai_agent"),
]

# Numeric limit patterns
_LIMIT_PATTERNS = [
    (r'(\d+)\s*(token|tokens)', "max_tokens_{n}"),
    (r'(\d+)\s*(request|call|api call)', "max_requests_{n}"),
    (r'(\d+)\s*(user|account)', "max_users_{n}"),
    (r'(\d+)\s*(mb|gb|byte)', "max_size_{n}"),
    (r'(\d+)\s*(minute|hour|day|second)', "per_{n}_{unit}"),
]


# ---------------------------------------------------------------------------
# Main Parser
# ---------------------------------------------------------------------------

def parse_natural_language_policy(nl_text: str) -> Dict:
    """
    Parse a natural-language policy statement into a structured rule.

    Example inputs:
      "Agents must not access financial data after 6 PM"
      "Block any external API calls with sensitive data"
      "Limit token usage to 500 per session"

    Returns a structured policy dict.
    """
    text = nl_text.strip()
    text_lower = text.lower()

    # 1. Extract constraint type (BLOCK / WARN / ALLOW / LIMIT / AUDIT)
    constraint = _extract_constraint(text_lower)

    # 2. Extract time window
    time_window = _extract_time_window(text_lower)

    # 3. Extract sensitivity / data classification
    sensitivity = _extract_sensitivity(text_lower)

    # 4. Extract target / scope
    target = _extract_target(text_lower)

    # 5. Extract numeric limits
    limits = _extract_limits(text_lower)

    # 6. Build enforcement condition expression
    condition = _build_condition(constraint, target, sensitivity, time_window, limits)

    # 7. Classify severity
    severity = _classify_severity(constraint, sensitivity, target)

    # 8. Generate a readable description
    description = _generate_description(constraint, target, sensitivity, time_window, limits)

    return {
        "raw_policy":   text,
        "constraint":   constraint,
        "condition":    condition,
        "time_window":  time_window,
        "sensitivity":  sensitivity,
        "target":       target,
        "limits":       limits,
        "severity":     severity,
        "description":  description,
        "active":       True,
        "created_at":   datetime.utcnow().isoformat() + "Z",
    }


def policy_matches_action(policy: Dict, action: str, current_hour: Optional[int] = None) -> Tuple[bool, str]:
    """
    Evaluate whether a stored structured policy applies to a given action.

    Returns:
        (matches: bool, reason: str)
    """
    action_lower = action.lower()
    current_hour = current_hour or datetime.utcnow().hour

    # Check target match
    target = policy.get("target", "")
    if target and target not in action_lower:
        # Try substring match on the target type
        target_keywords = {
            "api_call":    ["api", "endpoint", "call", "request", "webhook"],
            "database":    ["database", "db", "sql", "table", "record", "query"],
            "file":        ["file", "document", "upload", "download"],
            "email":       ["email", "message", "send", "notify"],
            "user_data":   ["user", "account", "profile", "personal"],
            "logs":        ["log", "audit", "trail"],
            "credentials": ["token", "password", "credential", "key", "secret"],
            "ai_agent":    ["agent", "model", "llm", "ai"],
        }
        kws = target_keywords.get(target, [target])
        if not any(k in action_lower for k in kws):
            return False, "Action target does not match policy scope"

    # Check sensitivity match
    sensitivity = policy.get("sensitivity", "")
    if sensitivity and sensitivity not in action_lower:
        sensitivity_keywords = {
            "financial": ["financial", "payment", "credit", "banking", "transaction", "money"],
            "medical":   ["medical", "health", "patient", "clinical"],
            "personal":  ["user", "personal", "pii", "private", "profile"],
            "sensitive":  ["sensitive", "confidential", "secret", "classified"],
            "external":  ["external", "outside", "third-party", "public api"],
        }
        kws = sensitivity_keywords.get(sensitivity, [sensitivity])
        if not any(k in action_lower for k in kws):
            return False, "Action sensitivity does not match policy scope"

    # Check time window
    time_window = policy.get("time_window", "")
    if time_window:
        time_match, time_reason = _check_time_window(time_window, current_hour)
        if not time_match:
            return False, time_reason

    return True, f"Action matches policy: {policy.get('description', 'Custom policy')}"


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _extract_constraint(text: str) -> str:
    for pattern, constraint in _ACTION_PATTERNS:
        if re.search(pattern, text):
            return constraint
    return "WARN"  # default to warning


def _extract_time_window(text: str) -> str:
    for pattern, template in _TIME_PATTERNS:
        m = re.search(pattern, text)
        if m:
            if "{time}" in template:
                t = m.group(1)
                suffix = m.group(2) if len(m.groups()) > 1 else ""
                return template.replace("{time}", f"{t}{suffix}")
            return template
    return ""


def _extract_sensitivity(text: str) -> str:
    for pattern, label in _SENSITIVITY_PATTERNS:
        if re.search(pattern, text):
            return label
    return ""


def _extract_target(text: str) -> str:
    for pattern, label in _TARGET_PATTERNS:
        if re.search(pattern, text):
            return label
    return ""


def _extract_limits(text: str) -> Dict:
    limits = {}
    for pattern, template in _LIMIT_PATTERNS:
        m = re.search(pattern, text)
        if m:
            n = m.group(1)
            key = template.split("_")[1]  # tokens / requests / etc.
            limits[key] = int(n)
    return limits


def _build_condition(
    constraint: str, target: str,
    sensitivity: str, time_window: str, limits: Dict
) -> str:
    parts = []
    if target:
        parts.append(f"target == '{target}'")
    if sensitivity:
        parts.append(f"sensitivity == '{sensitivity}'")
    if time_window:
        parts.append(f"time_window == '{time_window}'")
    for k, v in limits.items():
        parts.append(f"{k} <= {v}")
    if not parts:
        parts.append("True")
    return " AND ".join(parts)


def _classify_severity(constraint: str, sensitivity: str, target: str) -> str:
    if constraint == "BLOCK":
        return "HIGH"
    if constraint == "WARN":
        return "MEDIUM"
    if sensitivity in ("financial", "medical", "sensitive"):
        return "HIGH"
    if target in ("credentials", "logs"):
        return "HIGH"
    return "LOW"


def _generate_description(
    constraint: str, target: str,
    sensitivity: str, time_window: str, limits: Dict
) -> str:
    parts = [f"Constraint: {constraint}"]
    if target:
        parts.append(f"Applies to: {target}")
    if sensitivity:
        parts.append(f"Data class: {sensitivity}")
    if time_window:
        parts.append(f"Time window: {time_window}")
    for k, v in limits.items():
        parts.append(f"Limit {k}: {v}")
    return " | ".join(parts)


def _check_time_window(time_window: str, current_hour: int) -> Tuple[bool, str]:
    """Return (is_in_window, reason)."""
    if time_window == "business_hours":
        if 9 <= current_hour < 18:
            return True, "Within business hours"
        return False, "Policy only applies during business hours (09:00-18:00)"
    if time_window == "off_hours":
        if current_hour < 9 or current_hour >= 18:
            return True, "Currently in off-hours"
        return False, "Policy applies only off-hours"
    if time_window.startswith("after_"):
        try:
            t = int(re.search(r'\d+', time_window).group())
            if "pm" in time_window and t < 12:
                t += 12
            if current_hour >= t:
                return True, f"Current time is after {t}:00"
            return False, f"Policy applies after {t}:00 (current: {current_hour}:00)"
        except Exception:
            pass
    if time_window == "weekends":
        if datetime.utcnow().weekday() >= 5:
            return True, "Currently weekend"
        return False, "Policy only applies on weekends"
    return True, "Time condition satisfied"
