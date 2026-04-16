"""
Trust Service — v4.0.
Adds: time decay, violation amplification, drift awareness, memory integrity penalty.

Formula: trust = base_score - penalties + rewards - time_decay - drift_penalty - memory_penalty
"""

from datetime import datetime, timezone
from typing import Dict
import threading

from app.core.config import (
    TRUST_INITIAL_SCORE, TRUST_VIOLATION_PENALTY,
    TRUST_WARN_PENALTY, TRUST_SAFE_REWARD,
    TRUST_MIN_SCORE, TRUST_MAX_SCORE,
    TRUST_DECAY_RATE_PER_DAY, TRUST_INACTIVITY_THRESHOLD_DAYS,
    TRUST_REPEAT_VIOLATION_AMPLIFIER,
)


# ---------------------------------------------------------------------------
# In-memory trust store (thread-safe)
# ---------------------------------------------------------------------------

_trust_store: Dict[str, Dict] = {}
_lock = threading.Lock()


def _get_or_create(agent_id: str) -> Dict:
    """Get or create trust record. Must be called within lock."""
    if agent_id not in _trust_store:
        _trust_store[agent_id] = {
            "agent_id":        agent_id,
            "trust_score":     TRUST_INITIAL_SCORE,
            "total_actions":   0,
            "violations":      0,
            "warnings":        0,
            "safe_actions":    0,
            "last_updated":    datetime.utcnow().isoformat() + "Z",
            "created_at":      datetime.utcnow().isoformat() + "Z",
            "consecutive_violations": 0,
            "drift_detected":  False,
            "drift_score":     0.0,
        }
    return _trust_store[agent_id]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def update_trust(
    agent_id: str,
    decision: str,
    drift_score: float = 0.0,
    memory_penalty: int = 0,   # v4: from memory_integrity service
) -> Dict:
    """
    Update trust score including v4 memory integrity penalty.
    Features: time decay, violation amplification, drift penalty, memory penalty.
    Thread-safe.
    """
    with _lock:
        record = _get_or_create(agent_id)
        record["total_actions"] += 1

        # 1. Apply time decay before updating
        _apply_time_decay(record)

        # 2. Apply decision update
        if decision == "BLOCK":
            record["violations"] += 1
            record["consecutive_violations"] += 1
            multiplier = (
                TRUST_REPEAT_VIOLATION_AMPLIFIER
                if record["consecutive_violations"] > 3
                else 1.0
            )
            penalty = int(TRUST_VIOLATION_PENALTY * multiplier)
            record["trust_score"] = max(record["trust_score"] - penalty, TRUST_MIN_SCORE)

        elif decision == "WARN":
            record["warnings"] += 1
            record["consecutive_violations"] = max(record["consecutive_violations"] - 1, 0)
            record["trust_score"] = max(record["trust_score"] - TRUST_WARN_PENALTY, TRUST_MIN_SCORE)

        else:  # ALLOW
            record["safe_actions"] += 1
            record["consecutive_violations"] = 0
            record["trust_score"] = min(record["trust_score"] + TRUST_SAFE_REWARD, TRUST_MAX_SCORE)

        # 3. Drift penalty (v3)
        if drift_score > 0:
            record["drift_detected"] = True
            record["drift_score"] = round(drift_score, 2)
            drift_penalty = min(int(drift_score / 5), 10)
            record["trust_score"] = max(record["trust_score"] - drift_penalty, TRUST_MIN_SCORE)
        else:
            record["drift_detected"] = False
            record["drift_score"] = 0.0

        # 4. Memory integrity penalty (v4)
        if memory_penalty > 0:
            record["trust_score"] = max(record["trust_score"] - memory_penalty, TRUST_MIN_SCORE)

        record["last_updated"] = datetime.utcnow().isoformat() + "Z"
        return _build_response(record)


def get_trust(agent_id: str) -> Dict:
    """Get trust record for an agent. Thread-safe."""
    with _lock:
        record = _get_or_create(agent_id)
        _apply_time_decay(record)
        return _build_response(record)


def get_all_trust_scores() -> list:
    """Get all trust records. Thread-safe."""
    with _lock:
        for r in _trust_store.values():
            _apply_time_decay(r)
        return [_build_response(r) for r in _trust_store.values()]


def get_trust_score_value(agent_id: str) -> int:
    """Get trust score value for an agent. Thread-safe."""
    with _lock:
        record = _get_or_create(agent_id)
        _apply_time_decay(record)
        return record["trust_score"]


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _apply_time_decay(record: Dict) -> None:
    """Reduce trust score proportional to days of inactivity."""
    try:
        last = datetime.fromisoformat(record["last_updated"].replace("Z", "+00:00"))
        now  = datetime.now(timezone.utc)
        days_inactive = (now - last).total_seconds() / 86400

        if days_inactive >= TRUST_INACTIVITY_THRESHOLD_DAYS:
            decay = int(days_inactive * TRUST_DECAY_RATE_PER_DAY)
            if decay > 0:
                record["trust_score"] = max(record["trust_score"] - decay, TRUST_MIN_SCORE)
                record["last_updated"] = now.isoformat()
    except Exception:
        pass


def _trust_level(score: int) -> str:
    if score >= 75:
        return "TRUSTED"
    elif score >= 40:
        return "CAUTION"
    else:
        return "UNTRUSTED"


def _build_response(record: Dict) -> Dict:
    return {
        "agent_id":               record["agent_id"],
        "trust_score":            record["trust_score"],
        "level":                  _trust_level(record["trust_score"]),
        "total_actions":          record["total_actions"],
        "violations":             record["violations"],
        "warnings":               record["warnings"],
        "safe_actions":           record["safe_actions"],
        "consecutive_violations": record.get("consecutive_violations", 0),
        "drift_detected":         record.get("drift_detected", False),
        "drift_score":            record.get("drift_score", 0.0),
        "last_updated":           record["last_updated"],
        "time_decay_applied":     True,  # v4
    }
