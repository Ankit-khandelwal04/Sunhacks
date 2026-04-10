"""
Predictive Risk Forecasting Engine — v4.0

Uses statistical heuristics from audit history, drift trends, trust decay
trajectory, and recent risk averages to predict future risk level.

No ML dependency — fully deterministic.

Output predictions:
    LIKELY_SAFE   — agent trending safe, low drift, high trust
    AT_RISK       — mixed signals, monitoring warranted
    LIKELY_BLOCK  — escalating risk, decaying trust, high drift
"""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List

# ---------------------------------------------------------------------------
# In-memory forecast cache
# ---------------------------------------------------------------------------

# risk_score history per agent (capped at 50)
_risk_history: Dict[str, List[float]] = defaultdict(list)
_decision_history: Dict[str, List[str]] = defaultdict(list)

MAX_HISTORY = 50


def record_for_prediction(agent_id: str, risk_score: float, decision: str) -> None:
    """Called after each /agent/run to update prediction state."""
    _risk_history[agent_id].append(float(risk_score))
    _decision_history[agent_id].append(decision)

    if len(_risk_history[agent_id]) > MAX_HISTORY:
        _risk_history[agent_id] = _risk_history[agent_id][-MAX_HISTORY:]
        _decision_history[agent_id] = _decision_history[agent_id][-MAX_HISTORY:]


def predict_agent_risk(
    agent_id: str,
    trust_score: float = 100.0,
    drift_score: float = 0.0,
    drift_trend: str = "STABLE",
) -> Dict:
    """
    Predict the risk level of the agent's NEXT action.

    Returns:
        prediction    : LIKELY_SAFE | AT_RISK | LIKELY_BLOCK
        confidence    : float 0.0-1.0
        predicted_score: int (estimated next risk score)
        factors       : List[str] (key reasons)
        recommendation: str
    """
    risks = _risk_history.get(agent_id, [])
    decisions = _decision_history.get(agent_id, [])

    factors = []
    score_signal = 0.0  # negative = safe, positive = risky

    # ── 1. Recent risk moving average ──────────────────────────────────────
    if risks:
        recent_5 = risks[-5:]
        avg_recent = sum(recent_5) / len(recent_5)
        all_avg = sum(risks) / len(risks)

        if avg_recent > 70:
            score_signal += 3
            factors.append(f"Recent avg risk {avg_recent:.0f} — above kill-switch threshold")
        elif avg_recent > 50:
            score_signal += 1.5
            factors.append(f"Recent avg risk {avg_recent:.0f} — elevated")
        elif avg_recent < 25:
            score_signal -= 2
            factors.append(f"Recent avg risk {avg_recent:.0f} — consistently low")

        # Trend: is risk increasing?
        if len(risks) >= 4:
            first_half = sum(risks[:len(risks)//2]) / (len(risks)//2)
            second_half = sum(risks[len(risks)//2:]) / (len(risks) - len(risks)//2)
            delta = second_half - first_half
            if delta > 20:
                score_signal += 2
                factors.append(f"Risk escalating (+{delta:.0f} trend)")
            elif delta < -15:
                score_signal -= 1.5
                factors.append(f"Risk improving ({delta:.0f} trend)")
    else:
        factors.append("No risk history — insufficient data")

    # ── 2. Block/WARN rate ─────────────────────────────────────────────────
    if decisions:
        recent_10 = decisions[-10:]
        block_rate = sum(1 for d in recent_10 if d == "BLOCK") / len(recent_10)
        warn_rate = sum(1 for d in recent_10 if d == "WARN") / len(recent_10)

        if block_rate >= 0.4:
            score_signal += 3
            factors.append(f"High block rate ({block_rate:.0%} of recent actions)")
        elif block_rate >= 0.2:
            score_signal += 1.5
            factors.append(f"Moderate block rate ({block_rate:.0%})")
        if warn_rate >= 0.5:
            score_signal += 0.5
            factors.append(f"High warn rate ({warn_rate:.0%})")
        if block_rate == 0 and warn_rate == 0 and len(recent_10) >= 5:
            score_signal -= 2
            factors.append("All recent actions allowed — clean track record")

    # ── 3. Trust score signal ──────────────────────────────────────────────
    if trust_score < 30:
        score_signal += 3
        factors.append(f"Trust score critically low ({trust_score:.0f}/100)")
    elif trust_score < 50:
        score_signal += 1.5
        factors.append(f"Trust score degraded ({trust_score:.0f}/100)")
    elif trust_score >= 80:
        score_signal -= 1
        factors.append(f"Trust score high ({trust_score:.0f}/100)")

    # ── 4. Drift signal ────────────────────────────────────────────────────
    if drift_score > 25 or drift_trend == "ESCALATING":
        score_signal += 2
        factors.append(f"Behavior drift detected (score={drift_score:.1f}, trend={drift_trend})")
    elif drift_score > 10:
        score_signal += 0.5
        factors.append(f"Minor behavior drift (score={drift_score:.1f})")
    elif drift_trend == "IMPROVING":
        score_signal -= 0.5
        factors.append("Behavior drift improving")

    # ── Map score_signal to prediction ─────────────────────────────────────
    predicted_score = _estimate_next_score(risks, score_signal)

    if score_signal >= 3.5 or predicted_score >= 70:
        prediction = "LIKELY_BLOCK"
        confidence = min(0.5 + (score_signal - 3.5) * 0.1, 0.95)
        recommendation = "Immediately review agent permissions. Consider restricting to read-only role."
    elif score_signal >= 1.5 or predicted_score >= 45:
        prediction = "AT_RISK"
        confidence = 0.5 + abs(score_signal - 1.5) * 0.08
        confidence = min(confidence, 0.85)
        recommendation = "Monitor closely. Consider adding NL policies for this agent's action patterns."
    else:
        prediction = "LIKELY_SAFE"
        confidence = min(0.5 + abs(score_signal) * 0.1, 0.90)
        recommendation = "Agent is well-governed. Continue standard monitoring."

    return {
        "agent_id":        agent_id,
        "prediction":      prediction,
        "confidence":      round(confidence, 2),
        "predicted_score": predicted_score,
        "current_signal":  round(score_signal, 2),
        "factors":         factors[:5],
        "recommendation":  recommendation,
        "history_depth":   len(risks),
    }


def predict_all_agents(trust_scores: Dict[str, float], drift_data: Dict) -> List[Dict]:
    """Generate predictions for all tracked agents."""
    results = []
    all_agents = set(_risk_history.keys()) | set(trust_scores.keys())

    for agent_id in all_agents:
        trust = trust_scores.get(agent_id, 100.0)
        drift_info = drift_data.get(agent_id, {})
        drift_score = drift_info.get("drift_score", 0.0)
        drift_trend = drift_info.get("trend", "STABLE")

        pred = predict_agent_risk(agent_id, trust, drift_score, drift_trend)
        results.append(pred)

    # Sort: LIKELY_BLOCK first, then AT_RISK, then LIKELY_SAFE
    order = {"LIKELY_BLOCK": 0, "AT_RISK": 1, "LIKELY_SAFE": 2}
    results.sort(key=lambda x: order.get(x["prediction"], 3))
    return results


def _estimate_next_score(risks: List[float], signal: float) -> int:
    """Estimate next risk score based on history + signal."""
    if not risks:
        return 50 if signal > 0 else 25

    base = sum(risks[-3:]) / len(risks[-3:]) if len(risks) >= 3 else risks[-1]
    adjustment = signal * 8  # each unit of signal = ~8 risk points
    return int(min(max(base + adjustment, 0), 100))
