"""
Behavior Drift Detection Service (v3).
Detects long-term behavioral changes by comparing recent actions
to an established per-agent baseline profile.

Drift Score:
  - avg_risk_delta     : change in average risk score
  - action_novelty     : % of action types not seen in baseline
  - decision_shift     : change in BLOCK/WARN rates
  - frequency_delta    : unusual spike/drop in action rate

drift_score > DRIFT_SCORE_THRESHOLD → drift_detected = True
"""

from collections import Counter
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import threading

from app.core.config import (
    DRIFT_WINDOW_ENTRIES,
    DRIFT_SCORE_THRESHOLD,
    DRIFT_RISK_DELTA_THRESHOLD,
)


# ---------------------------------------------------------------------------
# In-memory baseline store per agent (thread-safe)
# ---------------------------------------------------------------------------

_baselines: Dict[str, Dict] = {}   # agent_id -> baseline profile
_recent_window: Dict[str, List[Dict]] = {}  # agent_id -> last N entries
_lock = threading.Lock()  # Thread safety for concurrent requests


def record_action(
    agent_id: str,
    action: str,
    risk_score: int,
    decision: str,
) -> None:
    """
    Record a new action into the rolling window for drift detection.
    Called automatically from agent_service.run_agent().
    Thread-safe.
    """
    with _lock:
        if agent_id not in _recent_window:
            _recent_window[agent_id] = []

        _recent_window[agent_id].append({
            "action":     action,
            "risk_score": risk_score,
            "decision":   decision,
            "timestamp":  datetime.utcnow().isoformat() + "Z",
        })

        # Keep only last 2x window for rolling comparison
        _recent_window[agent_id] = _recent_window[agent_id][-DRIFT_WINDOW_ENTRIES * 2:]

        # Update baseline once we have enough data
        total = len(_recent_window[agent_id])
        if total >= DRIFT_WINDOW_ENTRIES and total % (DRIFT_WINDOW_ENTRIES // 2) == 0:
            _update_baseline(agent_id)


def compute_drift(agent_id: str) -> Dict:
    """
    Compute behavioral drift for an agent.
    Thread-safe.

    Returns:
        {
            "drift_detected": bool,
            "drift_score":    float,
            "details":        Dict   -- breakdown of drift components
        }
    """
    with _lock:
        window = _recent_window.get(agent_id, [])
        baseline = _baselines.get(agent_id)

        # Not enough data for drift detection
        if len(window) < DRIFT_WINDOW_ENTRIES // 2 or not baseline:
            return {
                "drift_detected": False,
                "drift_score": 0.0,
                "details": {"status": "insufficient_data", "entries": len(window)},
            }

        # Use last N entries as the "recent" window
        recent = window[-DRIFT_WINDOW_ENTRIES:]

        # 1. Average risk delta
        recent_avg_risk = sum(e["risk_score"] for e in recent) / len(recent)
        risk_delta = abs(recent_avg_risk - baseline["avg_risk"])
        risk_component = min((risk_delta / DRIFT_RISK_DELTA_THRESHOLD) * 40, 40)

        # 2. Decision distribution shift
        recent_block_rate = sum(1 for e in recent if e["decision"] == "BLOCK") / len(recent)
        baseline_block_rate = baseline.get("block_rate", 0.0)
        block_delta = abs(recent_block_rate - baseline_block_rate)
        decision_component = min(block_delta * 50, 30)

        # 3. Action novelty (new action types not in baseline)
        baseline_actions = set(baseline.get("common_actions", []))
        recent_actions = {_extract_verb(e["action"]) for e in recent}
        novel_actions = recent_actions - baseline_actions
        novelty_rate = len(novel_actions) / max(len(recent_actions), 1)
        novelty_component = min(novelty_rate * 30, 20)

        # 4. Frequency spike
        freq_component = 0.0
        baseline_freq = baseline.get("avg_frequency", 0)
        if baseline_freq > 0:
            current_freq = len(recent)
            freq_ratio = current_freq / baseline_freq
            if freq_ratio > 2.0 or freq_ratio < 0.3:
                freq_component = min(abs(freq_ratio - 1.0) * 5, 10)

        # Total drift score (0-100)
        drift_score = round(risk_component + decision_component + novelty_component + freq_component, 2)
    drift_detected = drift_score > DRIFT_SCORE_THRESHOLD

    return {
        "drift_detected": drift_detected,
        "drift_score":    drift_score,
        "details": {
            "recent_avg_risk":       round(recent_avg_risk, 1),
            "baseline_avg_risk":     round(baseline["avg_risk"], 1),
            "risk_delta":            round(risk_delta, 1),
            "recent_block_rate":     round(recent_block_rate, 3),
            "baseline_block_rate":   round(baseline_block_rate, 3),
            "novel_action_types":    list(novel_actions),
            "novelty_rate":          round(novelty_rate, 3),
            "risk_component":        round(risk_component, 1),
            "decision_component":    round(decision_component, 1),
            "novelty_component":     round(novelty_component, 1),
            "freq_component":        round(freq_component, 1),
        },
    }


def get_agent_baseline(agent_id: str) -> Optional[Dict]:
    """Return the established baseline profile for an agent."""
    return _baselines.get(agent_id)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _update_baseline(agent_id: str) -> None:
    """Update baseline from the first half of the window (older data)."""
    window = _recent_window.get(agent_id, [])
    if len(window) < DRIFT_WINDOW_ENTRIES:
        return

    # Baseline = older half of window
    baseline_entries = window[:DRIFT_WINDOW_ENTRIES]

    avg_risk = sum(e["risk_score"] for e in baseline_entries) / len(baseline_entries)
    block_rate = sum(1 for e in baseline_entries if e["decision"] == "BLOCK") / len(baseline_entries)

    # Most common verb types
    verbs = [_extract_verb(e["action"]) for e in baseline_entries]
    verb_counts = Counter(verbs)
    common_actions = [v for v, _ in verb_counts.most_common(10)]

    _baselines[agent_id] = {
        "avg_risk":       avg_risk,
        "block_rate":     block_rate,
        "common_actions": common_actions,
        "avg_frequency":  len(baseline_entries),
        "established_at": datetime.utcnow().isoformat() + "Z",
    }


def _extract_verb(action: str) -> str:
    """Extract the primary verb from an action string."""
    words = action.lower().split()
    if words:
        return words[0]
    return "unknown"
