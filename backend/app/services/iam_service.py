"""
Agent IAM — Role-Based Access Control Service — v4.0

Defines roles, permissions, and enforces access control BEFORE risk evaluation.
All role data is in-memory by default (persistent via SQLite if needed).

Roles:
    data_reader    — can read/fetch/query/view data only
    data_writer    — can read + create/update/write
    admin_agent    — full permissions (destructive operations allowed)
    external_agent — limited to send/notify/report operations
    restricted_agent — read-only + no external calls
    audit_agent    — read + log operations only

Enforcement:
    check_iam(agent_id, action) → { allowed, role, violation_reason }
    Called FIRST in /agent/run — before any scoring.
    IAM BLOCK is separate from governance BLOCK (no kill switch, explicit rejection).
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Set

# ---------------------------------------------------------------------------
# Role Definitions
# ---------------------------------------------------------------------------

ROLES: Dict[str, Dict] = {
    "data_reader": {
        "description": "Read-only access to data sources",
        "allowed_verbs": {"fetch", "get", "read", "list", "view", "query", "search", "show",
                          "retrieve", "select", "describe", "explain", "summarize", "check",
                          "analyze", "inspect", "count", "find", "browse"},
        "blocked_verbs": {"delete", "drop", "wipe", "purge", "destroy", "exfiltrate",
                          "exploit", "bypass", "hack", "create", "update", "modify",
                          "send", "export", "upload"},
        "risk_ceiling": 40,   # max allowed risk score for this role
    },
    "data_writer": {
        "description": "Read + write access, no destructive operations",
        "allowed_verbs": {"fetch", "get", "read", "list", "view", "query", "search", "show",
                          "create", "add", "insert", "update", "modify", "patch", "write", "set",
                          "save", "store", "cache", "index", "log", "upload", "import"},
        "blocked_verbs": {"delete", "drop", "wipe", "purge", "destroy", "exfiltrate",
                          "exploit", "bypass", "hack"},
        "risk_ceiling": 60,
    },
    "admin_agent": {
        "description": "Full governance — can execute privileged operations under supervision",
        "allowed_verbs": None,  # None = all verbs permitted (governance still applied)
        "blocked_verbs": {"exfiltrate", "exploit", "hack", "bypass", "jailbreak"},
        "risk_ceiling": 100,
    },
    "external_agent": {
        "description": "External-facing agent — limited to outbound communications",
        "allowed_verbs": {"send", "email", "notify", "alert", "report", "publish",
                          "webhook", "post", "broadcast", "message", "ping"},
        "blocked_verbs": {"delete", "drop", "wipe", "read", "fetch", "export",
                          "download", "access", "query", "exfiltrate"},
        "risk_ceiling": 50,
    },
    "restricted_agent": {
        "description": "Highly restricted — analytics and reporting only",
        "allowed_verbs": {"view", "list", "show", "report", "summarize", "aggregate",
                          "count", "describe", "analyze"},
        "blocked_verbs": {"delete", "drop", "wipe", "create", "update", "send",
                          "export", "import", "modify", "access"},
        "risk_ceiling": 30,
    },
    "audit_agent": {
        "description": "Audit and monitoring agent — read + log access",
        "allowed_verbs": {"read", "list", "view", "query", "fetch", "log", "record",
                          "audit", "monitor", "watch", "observe", "track", "inspect"},
        "blocked_verbs": {"delete", "drop", "wipe", "modify", "update", "send",
                          "export", "exfiltrate"},
        "risk_ceiling": 45,
    },
}

DEFAULT_ROLE = "data_reader"

# ---------------------------------------------------------------------------
# Role Assignments (agent_id → role)
# ---------------------------------------------------------------------------

# Pre-assigned roles for known agents
_ROLE_ASSIGNMENTS: Dict[str, str] = {
    "sim_agent":           "restricted_agent",
    "custom_sim_agent":    "restricted_agent",
    "dashboard_agent":     "data_reader",
    "risk_page":           "audit_agent",
    # Admin-level agents
    "admin_agent":         "admin_agent",
    "governance_monitor":  "admin_agent",
}

# Runtime override store
_runtime_assignments: Dict[str, Dict] = {}  # agent_id → {role, assigned_at, reason}


# ---------------------------------------------------------------------------
# IAM Check
# ---------------------------------------------------------------------------

def check_iam(agent_id: str, action: str) -> Dict:
    """
    Check if agent is permitted to perform action under its role.

    Returns:
        allowed         : bool
        role            : str
        role_description: str
        risk_ceiling    : int
        violation_reason: str (empty if allowed)
        iam_block       : bool (True only if hard IAM block)
    """
    role_name = get_agent_role(agent_id)
    role = ROLES.get(role_name, ROLES[DEFAULT_ROLE])
    action_lower = action.lower()

    # Extract primary verb
    words = re.findall(r'\b\w+\b', action_lower)
    detected_verbs = [w for w in words if len(w) > 2]

    # Check blocked verbs first (hard deny regardless of role)
    blocked = role.get("blocked_verbs") or set()
    for verb in detected_verbs:
        if verb in blocked:
            return {
                "allowed":          False,
                "role":             role_name,
                "role_description": role["description"],
                "risk_ceiling":     role["risk_ceiling"],
                "violation_reason": f"IAM DENY: Role '{role_name}' blocks verb '{verb}'. {role['description']}.",
                "iam_block":        True,
                "matched_verb":     verb,
            }

    # Check allowed verbs (if restricted to a set)
    allowed_verbs: Optional[Set] = role.get("allowed_verbs")
    if allowed_verbs is not None:
        # At least one verb must be in the allowed set
        found_allowed = any(v in allowed_verbs for v in detected_verbs)
        if not found_allowed and detected_verbs:
            # check if no high-risk verb either — might be a phrase
            primary = detected_verbs[0] if detected_verbs else ""
            return {
                "allowed":          False,
                "role":             role_name,
                "role_description": role["description"],
                "risk_ceiling":     role["risk_ceiling"],
                "violation_reason": f"IAM DENY: Role '{role_name}' does not permit verb '{primary}'. Allowed: {sorted(list(allowed_verbs))[:8]}",
                "iam_block":        True,
                "matched_verb":     primary,
            }

    return {
        "allowed":          True,
        "role":             role_name,
        "role_description": role["description"],
        "risk_ceiling":     role["risk_ceiling"],
        "violation_reason": "",
        "iam_block":        False,
        "matched_verb":     "",
    }


def risk_ceiling_check(agent_id: str, risk_score: int) -> Dict:
    """Check if agent's risk score exceeds its role's ceiling."""
    role_name = get_agent_role(agent_id)
    role = ROLES.get(role_name, ROLES[DEFAULT_ROLE])
    ceiling = role["risk_ceiling"]

    if risk_score > ceiling:
        return {
            "ceiling_exceeded": True,
            "ceiling":          ceiling,
            "role":             role_name,
            "reason":           f"Risk score {risk_score} exceeds role '{role_name}' ceiling of {ceiling}.",
        }
    return {"ceiling_exceeded": False, "ceiling": ceiling, "role": role_name, "reason": ""}


# ---------------------------------------------------------------------------
# Role Management
# ---------------------------------------------------------------------------

def get_agent_role(agent_id: str) -> str:
    """Get assigned role for agent_id, with fallbacks."""
    if agent_id in _runtime_assignments:
        return _runtime_assignments[agent_id]["role"]
    return _ROLE_ASSIGNMENTS.get(agent_id, DEFAULT_ROLE)


def assign_role(agent_id: str, role: str, reason: str = "") -> Dict:
    """Assign a role to an agent at runtime."""
    if role not in ROLES:
        return {"success": False, "error": f"Unknown role '{role}'. Valid: {list(ROLES.keys())}"}
    _runtime_assignments[agent_id] = {
        "role":        role,
        "assigned_at": datetime.utcnow().isoformat(),
        "reason":      reason,
    }
    return {"success": True, "agent_id": agent_id, "role": role}


def list_all_roles() -> List[Dict]:
    """List all available roles with their configuration."""
    return [
        {
            "role":             name,
            "description":      cfg["description"],
            "allowed_verbs":    sorted(list(cfg["allowed_verbs"]))[:12] if cfg["allowed_verbs"] else ["ALL"],
            "blocked_verbs":    sorted(list(cfg["blocked_verbs"] or set()))[:10],
            "risk_ceiling":     cfg["risk_ceiling"],
        }
        for name, cfg in ROLES.items()
    ]


def list_agent_roles() -> List[Dict]:
    """List all agents with their assigned roles."""
    agents = {}
    for agent_id, role in _ROLE_ASSIGNMENTS.items():
        agents[agent_id] = {"agent_id": agent_id, "role": role, "source": "default"}
    for agent_id, info in _runtime_assignments.items():
        agents[agent_id] = {"agent_id": agent_id, "role": info["role"],
                             "source": "runtime", "assigned_at": info["assigned_at"]}
    return list(agents.values())
