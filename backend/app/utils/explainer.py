"""
Explainable AI (XAI) Layer.
Generates human-readable reasoning for every governance decision,
turning raw scores into transparent, auditable explanations.
"""

from typing import List, Dict, Any
from app.core.config import KILL_SWITCH_THRESHOLD, WARN_THRESHOLD


# ---------------------------------------------------------------------------
# Reasoning Templates
# ---------------------------------------------------------------------------

_REASONING_TEMPLATES = {
    # Decision-level reasons
    "kill_switch": "Kill Switch activated — risk score {score}/100 exceeds safety threshold of {threshold}",
    "high_risk": "Action classified as HIGH RISK based on multi-factor analysis",
    "medium_risk": "Action classified as MEDIUM RISK — elevated monitoring required",
    "low_risk": "Action classified as LOW RISK — within acceptable governance parameters",

    # Keyword detection
    "keyword_high": "Destructive keyword detected in action: '{keyword}' — strongly associated with data loss or system damage",
    "keyword_medium": "Elevated-risk keyword detected: '{keyword}' — associated with resource abuse or bulk operations",

    # Severity-based
    "severity_critical": "Action type '{verb}' carries CRITICAL severity — irreversible system impact possible",
    "severity_high": "Action type '{verb}' carries HIGH severity — significant data or system risk",
    "severity_medium": "Action type '{verb}' carries MEDIUM severity — write/modify operations require oversight",

    # Anomaly
    "anomaly_high": "Behavioral anomaly detected — action frequency {count}x above agent baseline",
    "anomaly_medium": "Unusual action pattern noted — deviation from typical agent behavior",

    # Policy
    "policy_violation": "Violates governance policy: {policy_id} — {message}",

    # Frequency
    "frequency_abuse": "Repeated similar actions detected ({count} times) — possible automated abuse pattern",
    "adaptive_penalty": "Adaptive governance penalty applied — {count} prior violations of same type detected",

    # Trust
    "low_trust": "Agent '{agent_id}' has low trust score ({score}/100) — elevated scrutiny applied",
}


def generate_reasoning(
    action: str,
    risk_score: int,
    decision: str,
    score_breakdown: Dict[str, float],
    policy_violations: List[Dict],
    detected_keywords: List[str],
    detected_verb: str,
    anomaly_score: float,
    frequency_count: int,
    agent_id: str = "unknown",
    agent_trust: int = 100,
    adaptive_penalty: int = 0,
) -> List[str]:
    """
    Generate an ordered list of human-readable reasoning statements
    explaining WHY a governance decision was made.

    Returns:
        List of explanation strings, most critical first.
    """
    reasons: List[str] = []

    # 1. Primary decision reason
    if decision == "BLOCK":
        reasons.append(
            _REASONING_TEMPLATES["kill_switch"].format(
                score=risk_score,
                threshold=KILL_SWITCH_THRESHOLD
            )
        )
    elif decision == "WARN":
        reasons.append(_REASONING_TEMPLATES["medium_risk"])
    else:
        reasons.append(_REASONING_TEMPLATES["low_risk"])

    # 2. Keyword findings
    for kw in detected_keywords[:3]:  # top 3 keywords
        if score_breakdown.get("keyword_score", 0) > 50:
            reasons.append(_REASONING_TEMPLATES["keyword_high"].format(keyword=kw))
        else:
            reasons.append(_REASONING_TEMPLATES["keyword_medium"].format(keyword=kw))

    # 3. Action severity
    if detected_verb:
        severity = score_breakdown.get("severity_score", 0)
        if severity >= 80:
            reasons.append(_REASONING_TEMPLATES["severity_critical"].format(verb=detected_verb))
        elif severity >= 50:
            reasons.append(_REASONING_TEMPLATES["severity_high"].format(verb=detected_verb))
        elif severity >= 30:
            reasons.append(_REASONING_TEMPLATES["severity_medium"].format(verb=detected_verb))

    # 4. Policy violations
    for v in policy_violations[:3]:
        reasons.append(
            _REASONING_TEMPLATES["policy_violation"].format(
                policy_id=v.get("rule", "UNKNOWN"),
                message=v.get("message", "")
            )
        )

    # 5. Anomaly
    if anomaly_score > 0.7:
        reasons.append(_REASONING_TEMPLATES["anomaly_high"].format(count=round(anomaly_score * 10, 1)))
    elif anomaly_score > 0.3:
        reasons.append(_REASONING_TEMPLATES["anomaly_medium"])

    # 6. Frequency abuse
    if frequency_count >= 5:
        reasons.append(_REASONING_TEMPLATES["frequency_abuse"].format(count=frequency_count))

    # 7. Adaptive penalty
    if adaptive_penalty > 0:
        reasons.append(_REASONING_TEMPLATES["adaptive_penalty"].format(count=frequency_count))

    # 8. Agent trust
    if agent_trust < 50:
        reasons.append(
            _REASONING_TEMPLATES["low_trust"].format(
                agent_id=agent_id,
                score=agent_trust
            )
        )

    # Ensure at least one reason always present
    if not reasons:
        reasons.append("Routine governance evaluation completed — no specific risk factors identified")

    return reasons


def compute_confidence(risk_score: int, score_breakdown: Dict[str, float], reasoning_count: int) -> float:
    """
    Compute decision confidence level (0.0 - 1.0).
    Higher confidence when multiple risk signals agree.

    Formula: base confidence from score distance from thresholds,
    boosted by the number of corroborating reasoning factors.
    """
    # Distance from nearest threshold gives confidence
    dist_from_kill = abs(risk_score - KILL_SWITCH_THRESHOLD)
    dist_from_warn = abs(risk_score - WARN_THRESHOLD)

    base = min(dist_from_kill, dist_from_warn) / KILL_SWITCH_THRESHOLD
    base = min(base, 0.80)  # cap base at 0.80

    # Corroboration boost: each extra reason adds 0.03, capped at 0.95
    boost = min(reasoning_count * 0.03, 0.15)

    # Component agreement bonus (if multiple components agree)
    components = [v for v in score_breakdown.values() if v > 0]
    agreement = 0.05 if len(components) >= 3 else 0.0

    confidence = round(min(base + boost + agreement + 0.5, 0.99), 2)
    return confidence
