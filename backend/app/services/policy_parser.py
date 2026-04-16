"""
Policy-as-Code Service (v3 + v4.1 RAG).
Stores, manages, and enforces natural-language policies at runtime.

Two-layer policy system:
  Layer 1: Built-in hardcoded rules (from v2 risk_engine.py POLICY_RULES)
  Layer 2: User-defined NL policies stored in SQLite

v4.1: Enhanced with RAG-based semantic policy retrieval for intelligent matching.
"""

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from app.core.config import AUDIT_DB_PATH, POLICY_DB_TABLE
from app.utils.nlp_policy_mapper import parse_natural_language_policy, policy_matches_action


_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Database Setup — shares the same audit.db
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(AUDIT_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(AUDIT_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_policy_table() -> None:
    """Create the nl_policies table if it doesn't exist."""
    sql = """
        CREATE TABLE IF NOT EXISTS """ + POLICY_DB_TABLE + """ (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            raw_policy  TEXT NOT NULL,
            constraint_ TEXT NOT NULL,
            condition   TEXT NOT NULL,
            time_window TEXT DEFAULT '',
            sensitivity TEXT DEFAULT '',
            target      TEXT DEFAULT '',
            severity    TEXT DEFAULT 'MEDIUM',
            description TEXT NOT NULL,
            active      INTEGER DEFAULT 1,
            created_at  TEXT NOT NULL,
            metadata    TEXT DEFAULT '{}'
        )
    """
    with _get_conn() as conn:
        conn.execute(sql)
        conn.commit()


# Initialise on import
_DB_AVAILABLE = False
_memory_policies: List[Dict] = []

try:
    init_policy_table()
    _DB_AVAILABLE = True
except Exception as e:
    print(f"[PolicyParser] DB unavailable, using in-memory policies: {e}")


# ---------------------------------------------------------------------------
# CRUD Operations
# ---------------------------------------------------------------------------

def add_policy(name: str, nl_text: str, metadata: Optional[Dict] = None) -> Dict:
    """
    Parse a natural language policy and persist it.

    Args:
        name    : human-readable policy name
        nl_text : e.g. "Agents must not access financial data after 6 PM"
        metadata: optional extra fields (author, tags, etc.)

    Returns:
        Full stored policy dict with assigned ID.
        
    Raises:
        ValueError: If a policy with the same name already exists
    """
    # Check for duplicate policy name
    if _DB_AVAILABLE:
        with _get_conn() as conn:
            existing = conn.execute(
                f"SELECT id FROM {POLICY_DB_TABLE} WHERE name = ? AND active = 1",
                (name,)
            ).fetchone()
            if existing:
                raise ValueError(f"Policy with name '{name}' already exists")
    else:
        for p in _memory_policies:
            if p["name"] == name and p["active"]:
                raise ValueError(f"Policy with name '{name}' already exists")
    
    parsed = parse_natural_language_policy(nl_text)
    policy_id = str(uuid.uuid4())[:12]

    record = {
        "id":          policy_id,
        "name":        name,
        "raw_policy":  nl_text,
        "constraint_": parsed["constraint"],
        "condition":   parsed["condition"],
        "time_window": parsed["time_window"],
        "sensitivity": parsed["sensitivity"],
        "target":      parsed["target"],
        "severity":    parsed["severity"],
        "description": parsed["description"],
        "active":      1,
        "created_at":  datetime.utcnow().isoformat() + "Z",
        "metadata":    json.dumps(metadata or {}),
    }

    if _DB_AVAILABLE:
        with _lock:
            with _get_conn() as conn:
                conn.execute(f"""
                    INSERT INTO {POLICY_DB_TABLE}
                    (id, name, raw_policy, constraint_, condition, time_window,
                     sensitivity, target, severity, description, active, created_at, metadata)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    record["id"], record["name"], record["raw_policy"],
                    record["constraint_"], record["condition"], record["time_window"],
                    record["sensitivity"], record["target"], record["severity"],
                    record["description"], record["active"], record["created_at"],
                    record["metadata"],
                ))
                conn.commit()
    else:
        _memory_policies.append(record)
    
    # Generate embedding for RAG (v4.1)
    try:
        from app.services.rag_engine import get_rag_engine
        rag_engine = get_rag_engine()
        success = rag_engine.generate_policy_embedding(policy_id, nl_text)
        if not success:
            print(f"[PolicyParser] Warning: Failed to generate embedding for policy {policy_id}")
    except Exception as e:
        print(f"[PolicyParser] Warning: Could not generate embedding for policy: {e}")

    return _to_response(record, parsed)


def list_policies(active_only: bool = True) -> List[Dict]:
    """Return all stored policies."""
    if _DB_AVAILABLE:
        where = "WHERE active = 1" if active_only else ""
        with _get_conn() as conn:
            rows = conn.execute(
                f"SELECT * FROM {POLICY_DB_TABLE} {where} ORDER BY created_at DESC"
            ).fetchall()
        return [_row_to_response(row) for row in rows]
    else:
        results = _memory_policies if not active_only else [p for p in _memory_policies if p["active"]]
        return [_mem_to_response(p) for p in results]


def get_policy(policy_id: str) -> Optional[Dict]:
    """Retrieve a single policy by ID."""
    if _DB_AVAILABLE:
        with _get_conn() as conn:
            row = conn.execute(
                f"SELECT * FROM {POLICY_DB_TABLE} WHERE id = ?", (policy_id,)
            ).fetchone()
        return _row_to_response(row) if row else None
    else:
        for p in _memory_policies:
            if p["id"] == policy_id:
                return _mem_to_response(p)
        return None


def deactivate_policy(policy_id: str) -> bool:
    """Soft-delete a policy (sets active=0)."""
    if _DB_AVAILABLE:
        with _lock:
            with _get_conn() as conn:
                affected = conn.execute(
                    f"UPDATE {POLICY_DB_TABLE} SET active=0 WHERE id=?", (policy_id,)
                ).rowcount
                conn.commit()
        return affected > 0
    else:
        for p in _memory_policies:
            if p["id"] == policy_id:
                p["active"] = 0
                return True
        return False


# ---------------------------------------------------------------------------
# Runtime Enforcement
# ---------------------------------------------------------------------------

def evaluate_nl_policies(action: str, agent_id: str = "unknown", use_rag: bool = True) -> Dict:
    """
    Evaluate an action against all active NL policies.
    
    Args:
        action: The action to evaluate
        agent_id: Agent identifier
        use_rag: Whether to use RAG-based semantic search (default: True)

    Returns:
        {
            "violations": List[Dict],   # policies that matched + were violated
            "applied_policies": int,    # how many active policies were checked
            "nl_constraint": str,       # BLOCK / WARN / ALLOW (strictest violation)
            "nl_policy_names": List[str],
            "rag_used": bool            # whether RAG was used
        }
    """
    # Check if RAG is enabled
    use_rag = use_rag and os.getenv("OLLAMA_ENABLE_RAG", "true").lower() == "true"
    
    violations = []
    
    if use_rag:
        # Use RAG-based semantic search
        try:
            from app.services.rag_engine import get_rag_engine
            rag_engine = get_rag_engine()
            
            # Find similar policies using semantic search
            similar_policies = rag_engine.find_similar_policies(
                query=action,
                top_k=5,  # Check top 5 most similar policies
                similarity_threshold=0.5
            )
            
            checked = len(similar_policies)
            
            # Evaluate each similar policy
            for policy in similar_policies:
                raw = {
                    "constraint_": policy.get("constraint"),
                    "target":      "",
                    "sensitivity": "",
                    "time_window": "",
                    "description": policy.get("description", ""),
                }
                matches, reason = policy_matches_action(
                    {
                        "constraint": raw["constraint_"],
                        "target":     raw["target"],
                        "sensitivity": raw["sensitivity"],
                        "time_window": raw["time_window"],
                        "description": raw["description"],
                    },
                    action
                )
                if matches:
                    violations.append({
                        "policy_id":   policy["id"],
                        "policy_name": policy["name"],
                        "constraint":  policy.get("constraint"),
                        "reason":      reason,
                        "severity":    policy.get("severity", "MEDIUM"),
                        "raw_policy":  policy.get("raw_policy", ""),
                        "similarity_score": policy.get("similarity_score", 0.0),
                    })
            
            rag_used = True
            
        except Exception as e:
            print(f"[PolicyParser] RAG evaluation failed, falling back to keyword matching: {e}")
            use_rag = False
    
    if not use_rag:
        # Fallback to traditional keyword-based matching
        active = list_policies(active_only=True)
        violations = []
        checked = len(active)

        for policy in active:
            raw = {
                "constraint_": policy.get("constraint"),
                "target":      policy.get("target", ""),
                "sensitivity": policy.get("sensitivity", ""),
                "time_window": policy.get("time_window", ""),
                "description": policy.get("description", ""),
            }
            matches, reason = policy_matches_action(
                {
                    "constraint": raw["constraint_"],
                    "target":     raw["target"],
                    "sensitivity": raw["sensitivity"],
                    "time_window": raw["time_window"],
                    "description": raw["description"],
                },
                action
            )
            if matches:
                violations.append({
                    "policy_id":   policy["id"],
                    "policy_name": policy["name"],
                    "constraint":  policy.get("constraint"),
                    "reason":      reason,
                    "severity":    policy.get("severity", "MEDIUM"),
                    "raw_policy":  policy.get("raw_policy", ""),
                })
        
        rag_used = False

    # Determine strictest constraint from violations
    nl_constraint = "ALLOW"
    for v in violations:
        c = v.get("constraint", "ALLOW")
        if c == "BLOCK":
            nl_constraint = "BLOCK"
            break
        if c == "WARN" and nl_constraint != "BLOCK":
            nl_constraint = "WARN"

    return {
        "violations":       violations,
        "applied_policies": checked if use_rag else len(list_policies(active_only=True)),
        "nl_constraint":    nl_constraint,
        "nl_policy_names":  [v["policy_name"] for v in violations],
        "rag_used":         rag_used,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_response(record: Dict, parsed: Dict) -> Dict:
    return {
        "id":          record["id"],
        "name":        record["name"],
        "raw_policy":  record["raw_policy"],
        "constraint":  record["constraint_"],
        "condition":   record["condition"],
        "time_window": record["time_window"],
        "sensitivity": record["sensitivity"],
        "target":      record["target"],
        "severity":    record["severity"],
        "description": record["description"],
        "active":      bool(record["active"]),
        "created_at":  record["created_at"],
        "parsed":      parsed,
    }


def _row_to_response(row: sqlite3.Row) -> Dict:
    d = dict(row)
    return {
        "id":          d["id"],
        "name":        d["name"],
        "raw_policy":  d["raw_policy"],
        "constraint":  d["constraint_"],
        "condition":   d["condition"],
        "time_window": d.get("time_window", ""),
        "sensitivity": d.get("sensitivity", ""),
        "target":      d.get("target", ""),
        "severity":    d.get("severity", "MEDIUM"),
        "description": d["description"],
        "active":      bool(d["active"]),
        "created_at":  d["created_at"],
    }


def _mem_to_response(p: Dict) -> Dict:
    return {
        "id":          p["id"],
        "name":        p["name"],
        "raw_policy":  p["raw_policy"],
        "constraint":  p["constraint_"],
        "condition":   p["condition"],
        "time_window": p.get("time_window", ""),
        "sensitivity": p.get("sensitivity", ""),
        "target":      p.get("target", ""),
        "severity":    p.get("severity", "MEDIUM"),
        "description": p["description"],
        "active":      bool(p["active"]),
        "created_at":  p["created_at"],
    }
