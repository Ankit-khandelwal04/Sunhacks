"""
Upgraded Audit Store — v3.0.
Adds columns for: parent_agent_id, chain_id, chain_depth,
compliance_flags, drift_score.
Backwards compatible: new columns are nullable with defaults.
"""

import json
import os
import sqlite3
import threading
from datetime import datetime
from typing import Dict, List, Optional

from app.core.config import AUDIT_DB_PATH, AUDIT_MAX_HISTORY


_lock = threading.Lock()


def _get_connection() -> sqlite3.Connection:
    """Get a database connection. Caller must close it or use as context manager."""
    os.makedirs(os.path.dirname(AUDIT_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(AUDIT_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    """Create audit table and add v3 columns if they don't exist."""
    conn = _get_connection()
    try:
        # Base table (v2 schema)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp         TEXT NOT NULL,
                agent_id          TEXT NOT NULL,
                action            TEXT NOT NULL,
                risk_score        INTEGER NOT NULL,
                confidence        REAL NOT NULL DEFAULT 0.5,
                decision          TEXT NOT NULL,
                kill_switch       INTEGER NOT NULL DEFAULT 0,
                policy_violations TEXT NOT NULL DEFAULT '[]',
                reasoning         TEXT NOT NULL DEFAULT '[]',
                session_id        TEXT,
                score_breakdown   TEXT NOT NULL DEFAULT '{}'
            )
        """)

        # v3 columns — added with ALTER TABLE if not present
        _add_column_if_missing(conn, "parent_agent_id", "TEXT DEFAULT NULL")
        _add_column_if_missing(conn, "chain_id",        "TEXT DEFAULT NULL")
        _add_column_if_missing(conn, "chain_depth",     "INTEGER DEFAULT 0")
        _add_column_if_missing(conn, "compliance_flags","TEXT DEFAULT '[]'")
        _add_column_if_missing(conn, "drift_score",     "REAL DEFAULT 0.0")
        _add_column_if_missing(conn, "drift_detected",  "INTEGER DEFAULT 0")
        # v4 columns
        _add_column_if_missing(conn, "injection_score",        "REAL DEFAULT 0.0")
        _add_column_if_missing(conn, "injection_detected",     "INTEGER DEFAULT 0")
        _add_column_if_missing(conn, "memory_integrity_score", "REAL DEFAULT 100.0")
        _add_column_if_missing(conn, "prediction",             "TEXT DEFAULT NULL")
        _add_column_if_missing(conn, "sandbox_executed",       "INTEGER DEFAULT 0")
        _add_column_if_missing(conn, "cost_impact",            "REAL DEFAULT 0.0")

        conn.commit()
    finally:
        conn.close()


def _add_column_if_missing(conn: sqlite3.Connection, column: str, col_def: str) -> None:
    """Add a column to audit_log only if it doesn't already exist."""
    existing = [row[1] for row in conn.execute("PRAGMA table_info(audit_log)").fetchall()]
    if column not in existing:
        conn.execute(f"ALTER TABLE audit_log ADD COLUMN {column} {col_def}")


# Initialise on import
try:
    _init_db()
    _DB_AVAILABLE = True
except Exception as _e:
    print(f"[AuditStore] SQLite unavailable, using in-memory: {_e}")
    _DB_AVAILABLE = False

_memory_store: List[Dict] = []
_memory_id_counter = 0


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def write_audit_entry(
    agent_id: str,
    action: str,
    risk_score: int,
    decision: str,
    confidence: float = 0.5,
    kill_switch: bool = False,
    policy_violations: Optional[List] = None,
    reasoning: Optional[List[str]] = None,
    session_id: Optional[str] = None,
    score_breakdown: Optional[Dict] = None,
    # v3 fields
    parent_agent_id: Optional[str] = None,
    chain_id: Optional[str] = None,
    chain_depth: int = 0,
    compliance_flags: Optional[List] = None,
    drift_score: float = 0.0,
    drift_detected: bool = False,
    # v4 fields
    injection_score: float = 0.0,
    injection_detected: bool = False,
    memory_integrity_score: float = 100.0,
    prediction: Optional[str] = None,
    sandbox_executed: bool = False,
    cost_impact: float = 0.0,
) -> int:
    """Persist a governance decision. Returns assigned record ID."""
    global _memory_id_counter

    timestamp = datetime.utcnow().isoformat() + "Z"
    pv_json   = json.dumps(policy_violations or [])
    rs_json   = json.dumps(reasoning or [])
    sb_json   = json.dumps(score_breakdown or {})
    cf_json   = json.dumps(compliance_flags or [])

    if _DB_AVAILABLE:
        with _lock:
            conn = _get_connection()
            try:
                cursor = conn.execute(
                    """INSERT INTO audit_log
                       (timestamp, agent_id, action, risk_score, confidence,
                        decision, kill_switch, policy_violations, reasoning,
                        session_id, score_breakdown,
                        parent_agent_id, chain_id, chain_depth,
                        compliance_flags, drift_score, drift_detected,
                        injection_score, injection_detected,
                        memory_integrity_score, prediction,
                        sandbox_executed, cost_impact)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (timestamp, agent_id, action, risk_score, confidence,
                     decision, int(kill_switch), pv_json, rs_json,
                     session_id, sb_json,
                     parent_agent_id, chain_id, chain_depth,
                     cf_json, drift_score, int(drift_detected),
                     injection_score, int(injection_detected),
                     memory_integrity_score, prediction,
                     int(sandbox_executed), cost_impact)
                )
                conn.commit()
                return cursor.lastrowid
            finally:
                conn.close()
    else:
        _memory_id_counter += 1
        _memory_store.append({
            "id": _memory_id_counter,
            "timestamp": timestamp,
            "agent_id": agent_id,
            "action": action,
            "risk_score": risk_score,
            "confidence": confidence,
            "decision": decision,
            "kill_switch": kill_switch,
            "policy_violations": policy_violations or [],
            "reasoning": reasoning or [],
            "session_id": session_id,
            "score_breakdown": score_breakdown or {},
            "parent_agent_id": parent_agent_id,
            "chain_id": chain_id,
            "chain_depth": chain_depth,
            "compliance_flags": compliance_flags or [],
            "drift_score": drift_score,
            "drift_detected": drift_detected,
            "injection_score": injection_score,
            "injection_detected": injection_detected,
            "memory_integrity_score": memory_integrity_score,
            "prediction": prediction,
            "sandbox_executed": sandbox_executed,
            "cost_impact": cost_impact,
        })
        return _memory_id_counter


# ---------------------------------------------------------------------------
# Read — history
# ---------------------------------------------------------------------------

def get_audit_history(
    agent_id: Optional[str] = None,
    decision: Optional[str] = None,
    min_risk: Optional[int] = None,
    max_risk: Optional[int] = None,
    chain_id: Optional[str] = None,
    limit: int = 50,
) -> List[Dict]:
    limit = min(limit, AUDIT_MAX_HISTORY)

    if _DB_AVAILABLE:
        conditions, params = [], []
        if agent_id:
            conditions.append("agent_id = ?"); params.append(agent_id)
        if decision:
            conditions.append("decision = ?"); params.append(decision.upper())
        if min_risk is not None:
            conditions.append("risk_score >= ?"); params.append(min_risk)
        if max_risk is not None:
            conditions.append("risk_score <= ?"); params.append(max_risk)
        if chain_id:
            conditions.append("chain_id = ?"); params.append(chain_id)

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        params.append(limit)

        conn = _get_connection()
        try:
            rows = conn.execute(
                f"SELECT * FROM audit_log {where} ORDER BY id DESC LIMIT ?", params
            ).fetchall()
            return [_row_to_dict(r) for r in rows]
        finally:
            conn.close()

    else:
        results = _memory_store[:]
        if agent_id:  results = [r for r in results if r["agent_id"] == agent_id]
        if decision:  results = [r for r in results if r["decision"] == decision.upper()]
        if min_risk is not None: results = [r for r in results if r["risk_score"] >= min_risk]
        if max_risk is not None: results = [r for r in results if r["risk_score"] <= max_risk]
        if chain_id:  results = [r for r in results if r.get("chain_id") == chain_id]
        return list(reversed(results))[:limit]


# ---------------------------------------------------------------------------
# Read — chain
# ---------------------------------------------------------------------------

def get_chain_entries(chain_id: str) -> List[Dict]:
    """Return all audit entries in a given agent chain, ordered by depth."""
    if _DB_AVAILABLE:
        conn = _get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM audit_log WHERE chain_id = ? ORDER BY chain_depth ASC, id ASC",
                (chain_id,)
            ).fetchall()
            return [_row_to_dict(r) for r in rows]
        finally:
            conn.close()
    else:
        results = [r for r in _memory_store if r.get("chain_id") == chain_id]
        return sorted(results, key=lambda x: x.get("chain_depth", 0))


# ---------------------------------------------------------------------------
# Read — timeline
# ---------------------------------------------------------------------------

def get_agent_timeline(agent_id: str, limit: int = 100) -> List[Dict]:
    """Return chronological risk timeline for an agent."""
    limit = min(limit, AUDIT_MAX_HISTORY)
    if _DB_AVAILABLE:
        conn = _get_connection()
        try:
            rows = conn.execute(
                """SELECT id, timestamp, risk_score, decision, confidence,
                          kill_switch, drift_detected, drift_score
                   FROM audit_log WHERE agent_id = ?
                   ORDER BY id ASC LIMIT ?""",
                (agent_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()
    else:
        results = [r for r in _memory_store if r["agent_id"] == agent_id]
        return [
            {
                "id": r["id"],
                "timestamp": r["timestamp"],
                "risk_score": r["risk_score"],
                "decision": r["decision"],
                "confidence": r["confidence"],
                "kill_switch": r["kill_switch"],
                "drift_detected": r.get("drift_detected", False),
                "drift_score": r.get("drift_score", 0.0),
            }
            for r in results
        ][:limit]


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

def get_audit_stats() -> Dict:
    if _DB_AVAILABLE:
        conn = _get_connection()
        try:
            row = conn.execute("""
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN decision='ALLOW' THEN 1 ELSE 0 END) as allowed,
                    SUM(CASE WHEN decision='WARN'  THEN 1 ELSE 0 END) as warned,
                    SUM(CASE WHEN decision='BLOCK' THEN 1 ELSE 0 END) as blocked,
                    SUM(CASE WHEN risk_score > 70  THEN 1 ELSE 0 END) as high_risk,
                    AVG(risk_score) as avg_risk
                FROM audit_log
            """).fetchone()

            agents = conn.execute("""
                SELECT agent_id, COUNT(*) as cnt,
                       AVG(risk_score) as avg_risk,
                       SUM(CASE WHEN decision='BLOCK' THEN 1 ELSE 0 END) as blocks
                FROM audit_log
                GROUP BY agent_id ORDER BY blocks DESC LIMIT 5
            """).fetchall()

            return {
                "total":      row["total"] or 0,
                "allowed":    row["allowed"] or 0,
                "warned":     row["warned"] or 0,
                "blocked":    row["blocked"] or 0,
                "high_risk":  row["high_risk"] or 0,
                "avg_risk":   round(row["avg_risk"] or 0, 1),
                "top_agents": [dict(a) for a in agents],
            }
        finally:
            conn.close()
    else:
        total   = len(_memory_store)
        allowed = sum(1 for r in _memory_store if r["decision"] == "ALLOW")
        warned  = sum(1 for r in _memory_store if r["decision"] == "WARN")
        blocked = sum(1 for r in _memory_store if r["decision"] == "BLOCK")
        high    = sum(1 for r in _memory_store if r["risk_score"] > 70)
        avg     = (sum(r["risk_score"] for r in _memory_store) / total) if total else 0
        return {
            "total": total, "allowed": allowed, "warned": warned,
            "blocked": blocked, "high_risk": high,
            "avg_risk": round(avg, 1), "top_agents": [],
        }


def _row_to_dict(row: sqlite3.Row) -> Dict:
    d = dict(row)
    d["policy_violations"] = json.loads(d.get("policy_violations", "[]"))
    d["reasoning"]         = json.loads(d.get("reasoning", "[]"))
    d["score_breakdown"]   = json.loads(d.get("score_breakdown", "{}"))
    d["compliance_flags"]  = json.loads(d.get("compliance_flags", "[]"))
    d["kill_switch"]       = bool(d.get("kill_switch", 0))
    d["drift_detected"]    = bool(d.get("drift_detected", 0))
    return d
