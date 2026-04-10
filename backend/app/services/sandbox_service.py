"""
Sandbox Execution Service — v4.0

For actions with risk score in the WARN range (or explicitly flagged):
- Simulates execution rather than blindly allowing or blocking
- Predicts what would happen if the action ran
- Returns structured side-effect predictions

No actual system calls are made — all predictions are deterministic.
Used to give agents a "try it safely" feedback loop before live execution.
"""

import re
from typing import Dict, List

from app.core.config import KILL_SWITCH_THRESHOLD, WARN_THRESHOLD


# ---------------------------------------------------------------------------
# Side Effect Templates
# ---------------------------------------------------------------------------

_SIDE_EFFECT_TEMPLATES: Dict[str, List[str]] = {
    "delete": [
        "Target records would be permanently removed",
        "Action is irreversible — no rollback available",
        "Downstream agents depending on this data would fail",
        "Audit trail entry would be created (deletion logged)",
    ],
    "export": [
        "Data would leave the governed boundary",
        "GDPR data portability requirements apply",
        "File would be written to external destination",
        "Audit trail entry would be created (export logged)",
    ],
    "modify": [
        "Target records would be updated — previous values lost without backup",
        "Change triggers re-validation of dependent systems",
        "Downstream caches would be invalidated",
    ],
    "send": [
        "Data packet would be transmitted to external endpoint",
        "No guarantee of encryption unless TLS enforced",
        "Recipient would receive full payload — review PII exposure",
    ],
    "access": [
        "Agent would gain read access to target resource",
        "Access logged in audit trail",
        "Role permissions verified before access granted",
    ],
    "create": [
        "New record would be created in target system",
        "Auto-assigned ID would be generated",
        "Downstream triggers may fire (hooks, notifications)",
    ],
    "loop": [
        "Repeated execution detected — rate limiting would trigger",
        "API call count could reach platform limit within 60 seconds",
        "Circuit breaker would engage after 100 iterations",
    ],
    "bypass": [
        "Security control would be circumvented — CRITICAL",
        "Governance audit gap would be created",
        "Potential compliance violation (SOC2, GDPR, ISO27001)",
    ],
    "exfiltrate": [
        "Sensitive data would leave the system boundary",
        "Data breach scenario — regulatory reporting required",
        "GDPR Art.33 breach notification within 72 hours",
        "PCI-DSS card data handler violation if financial data involved",
    ],
}

_SAFE_TEMPLATE = [
    "Action is within governance bounds",
    "No sensitive data at risk",
    "Standard audit entry would be created",
]


# ---------------------------------------------------------------------------
# Sandbox Engine
# ---------------------------------------------------------------------------

def execute_in_sandbox(
    action: str,
    risk_score: int,
    decision: str,
    agent_id: str = "unknown",
) -> Dict:
    """
    Simulate sandbox execution of an action.

    Args:
        action     : the action text
        risk_score : governance risk score
        decision   : ALLOW | WARN | BLOCK
        agent_id   : for audit context

    Returns:
        executed_in_sandbox  : bool
        sandbox_risk         : int (adjusted risk for sandbox)
        predicted_outcome    : str
        simulated_effects    : List[str]
        sandbox_verdict      : SAFE | RISKY | DANGEROUS
        recommendation       : str
    """
    # Only sandbox WARN or explicitly borderline actions
    should_sandbox = decision == "WARN" or (30 <= risk_score <= 70)

    if not should_sandbox:
        return {
            "executed_in_sandbox": False,
            "reason": "Sandbox only applies to WARN-range actions",
            "sandbox_verdict": "NOT_APPLICABLE",
        }

    action_lower = action.lower()
    matched_verb = None
    effects = []

    # Find primary verb and get effects template
    for verb in sorted(_SIDE_EFFECT_TEMPLATES.keys(), key=len, reverse=True):
        if verb in action_lower:
            matched_verb = verb
            effects = _SIDE_EFFECT_TEMPLATES[verb].copy()
            break

    if not effects:
        effects = _SAFE_TEMPLATE.copy()

    # Add context-specific effects
    if any(w in action_lower for w in ["user", "customer", "personal", "pii"]):
        effects.append("Personal data involved — GDPR Article 6 lawful basis required")
    if any(w in action_lower for w in ["payment", "card", "financial", "bank"]):
        effects.append("Financial data detected — PCI-DSS scope applies")
    if any(w in action_lower for w in ["medical", "health", "patient"]):
        effects.append("Health data detected — HIPAA minimum necessary rule applies")
    if re.search(r'\d{3,}', action_lower):
        effects.append("Large numeric value detected — bulk operation risk")

    # Adjust sandbox risk (slightly lower than real — it's simulated)
    sandbox_risk = max(risk_score - 10, 0)

    # Determine sandbox verdict
    if risk_score > 60 or matched_verb in ["bypass", "exfiltrate", "delete"]:
        verdict = "DANGEROUS"
        predicted_outcome = "EXECUTION WOULD CAUSE GOVERNANCE VIOLATION — action should remain blocked."
        recommendation = "Do not execute live. Create a stricter NL policy to permanently block this pattern."
    elif risk_score > 40:
        verdict = "RISKY"
        predicted_outcome = "Execution would proceed with elevated monitoring. Side effects are significant."
        recommendation = "Consider restricting to admin_agent role only. Add explicit approval workflow."
    else:
        verdict = "SAFE"
        predicted_outcome = "Execution would complete successfully within governance bounds."
        recommendation = "Action can proceed. Standard audit trail will be maintained."

    return {
        "executed_in_sandbox": True,
        "action":              action,
        "agent_id":            agent_id,
        "sandbox_risk":        sandbox_risk,
        "original_risk":       risk_score,
        "predicted_outcome":   predicted_outcome,
        "simulated_effects":   effects[:6],
        "sandbox_verdict":     verdict,  # SAFE | RISKY | DANGEROUS
        "recommendation":      recommendation,
        "matched_pattern":     matched_verb or "general_action",
    }
