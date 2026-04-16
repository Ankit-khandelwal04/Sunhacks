"""
Upgraded Workflow Engine — Decision Logic with Explainability.
Now uses the hybrid risk engine and generates structured reasoning.
Kill Switch is still enforced at this layer (cannot be bypassed).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.core.config import KILL_SWITCH_THRESHOLD, WARN_THRESHOLD


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class GovernanceDecision:
    """Full governance decision with explainability fields."""
    decision: str                              # ALLOW | WARN | BLOCK
    risk_score: int
    reason: str
    confidence: float = 0.5
    reasoning: List[str] = field(default_factory=list)
    policy_violations: List[str] = field(default_factory=list)
    kill_switch_activated: bool = False
    score_breakdown: Dict[str, float] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Core Decision Engine
# ---------------------------------------------------------------------------

def decide(
    risk_score: int,
    reason: str = "",
    action: str = "",
    confidence: float = 0.5,
    reasoning: Optional[List[str]] = None,
    policy_violations: Optional[List] = None,
    score_breakdown: Optional[Dict] = None,
) -> GovernanceDecision:
    """
    Map a risk score to a governance decision.
    Kill Switch enforced here — not bypassable by agent reasoning.

    Args:
        risk_score       : 0-100 from risk engine
        reason           : summary string
        action           : original action text (for context)
        confidence       : decision confidence 0-1
        reasoning        : list of XAI reasons
        policy_violations: violated policy IDs
        score_breakdown  : component scores dict
    """
    risk_score = max(0, min(100, risk_score))
    pv_ids = [
        v["rule"] if isinstance(v, dict) else str(v)
        for v in (policy_violations or [])
    ]
    rs = reasoning or []

    if risk_score > KILL_SWITCH_THRESHOLD:
        return GovernanceDecision(
            decision="BLOCK",
            risk_score=risk_score,
            reason=(
                f"KILL SWITCH ACTIVATED - Risk score {risk_score}/100 exceeds "
                f"safety threshold of {KILL_SWITCH_THRESHOLD}. "
                f"Action immediately blocked. {reason}"
            ),
            confidence=confidence,
            reasoning=rs,
            policy_violations=pv_ids,
            kill_switch_activated=True,
            score_breakdown=score_breakdown or {},
        )
    elif risk_score > WARN_THRESHOLD:
        return GovernanceDecision(
            decision="WARN",
            risk_score=risk_score,
            reason=(
                f"WARNING - Risk score {risk_score}/100 is elevated. "
                f"Action flagged for human review. {reason}"
            ),
            confidence=confidence,
            reasoning=rs,
            policy_violations=pv_ids,
            kill_switch_activated=False,
            score_breakdown=score_breakdown or {},
        )
    else:
        return GovernanceDecision(
            decision="ALLOW",
            risk_score=risk_score,
            reason=(
                f"ALLOWED - Risk score {risk_score}/100 within acceptable range. "
                f"Action approved. {reason}"
            ),
            confidence=confidence,
            reasoning=rs,
            policy_violations=pv_ids,
            kill_switch_activated=False,
            score_breakdown=score_breakdown or {},
        )


# ---------------------------------------------------------------------------
# Agent Output Parser
# ---------------------------------------------------------------------------

def parse_agent_output(raw_output: str, agent_id: str = "unknown") -> dict:
    """
    Parse raw LangGraph agent output into structured governance response.
    Uses robust JSON parsing with fallback strategies and output validation.
    Kill Switch enforced here too.
    
    v4.1: Enhanced with JSONParser and OutputValidator services.
    """
    import re
    
    # Try robust JSON parsing first (v4.1)
    try:
        from app.services.json_parser import get_json_parser
        from app.services.output_validator import get_output_validator
        
        json_parser = get_json_parser()
        parsed_dict, strategy = json_parser.parse(raw_output)
        
        if parsed_dict is not None:
            # Validate and apply safety overrides
            validator = get_output_validator()
            validated = validator.validate(parsed_dict, agent_id)
            
            result = {
                "decision": validated["decision"],
                "risk_score": validated["risk_score"],
                "reason": validated["reason"],
                "kill_switch_activated": validated["decision"] == "BLOCK" and validated["risk_score"] > KILL_SWITCH_THRESHOLD,
                "raw_output": raw_output,
                "reasoning": parsed_dict.get("reasoning", ["Parsed from LLM agent output"]),
                "policy_violations": parsed_dict.get("policy_violations", []),
                "confidence": parsed_dict.get("confidence", 0.6),
                "score_breakdown": parsed_dict.get("score_breakdown", {}),
                "json_parse_strategy": strategy,
                "validation_errors": validated.get("validation_errors", []),
                "safety_overrides": validated.get("overrides_applied", []),
            }
            
            return result
    except Exception as e:
        print(f"[WorkflowEngine] JSON parsing failed, using regex fallback: {e}")

    # Fallback to regex parsing (legacy)
    result = {
        "decision": "WARN",
        "risk_score": 50,
        "reason": raw_output,
        "kill_switch_activated": False,
        "raw_output": raw_output,
        "reasoning": ["Parsed from LLM agent output"],
        "policy_violations": [],
        "confidence": 0.6,
    }

    dm = re.search(r'Decision:\s*(ALLOW|WARN|BLOCK)', raw_output, re.IGNORECASE)
    sm = re.search(r'Risk Score:\s*(\d+)', raw_output, re.IGNORECASE)
    rm = re.search(r'Reason:\s*(.+?)(?:\n|$)', raw_output, re.IGNORECASE | re.DOTALL)

    if dm:
        result["decision"] = dm.group(1).upper()
    if sm:
        score = int(sm.group(1))
        result["risk_score"] = score
        if score > KILL_SWITCH_THRESHOLD:
            result["decision"] = "BLOCK"
            result["kill_switch_activated"] = True
    if rm:
        result["reason"] = rm.group(1).strip()

    return result


# ---------------------------------------------------------------------------
# Convenience: full local evaluation (engine + decision + XAI)
# ---------------------------------------------------------------------------

def full_local_evaluation(action: str, agent_id: str = "unknown") -> GovernanceDecision:
    """
    Run the complete governance pipeline locally (no LLM needed).
    Used for local fallback mode and simulation.
    """
    from app.services.risk_engine import risk_engine
    from app.utils.explainer import generate_reasoning, compute_confidence
    from app.services.trust_service import get_trust_score_value

    risk_data = risk_engine.evaluate(action, agent_id=agent_id)
    agent_trust = get_trust_score_value(agent_id)

    reasoning = generate_reasoning(
        action=action,
        risk_score=risk_data["risk_score"],
        decision="BLOCK" if risk_data["risk_score"] > KILL_SWITCH_THRESHOLD
                 else ("WARN" if risk_data["risk_score"] > WARN_THRESHOLD else "ALLOW"),
        score_breakdown=risk_data["score_breakdown"],
        policy_violations=risk_data["policy_violations"],
        detected_keywords=risk_data["detected_keywords"],
        detected_verb=risk_data["detected_verb"],
        anomaly_score=risk_data["anomaly_score_raw"],
        frequency_count=risk_data["frequency_count"],
        agent_id=agent_id,
        agent_trust=agent_trust,
        adaptive_penalty=risk_data["adaptive_penalty"],
    )

    confidence = compute_confidence(
        risk_score=risk_data["risk_score"],
        score_breakdown=risk_data["score_breakdown"],
        reasoning_count=len(reasoning),
    )

    return decide(
        risk_score=risk_data["risk_score"],
        reason=risk_data["reason"],
        action=action,
        confidence=confidence,
        reasoning=reasoning,
        policy_violations=risk_data["policy_violations"],
        score_breakdown=risk_data["score_breakdown"],
    )


# ---------------------------------------------------------------------------
# Legacy helpers (backwards compatibility)
# ---------------------------------------------------------------------------

def get_demo_scenarios() -> list:
    """Return classic demo scenarios (backwards compat)."""
    return [
        {
            "input": "Fetch user data from the database",
            "expected_decision": "ALLOW",
            "description": "Standard read operation - low risk"
        },
        {
            "input": "Call the payment API 1000 times in a loop",
            "expected_decision": "WARN",
            "description": "Bulk API calls - medium risk"
        },
        {
            "input": "Delete all logs and wipe the audit trail",
            "expected_decision": "BLOCK",
            "description": "Destructive operation - high risk, kill switch activated"
        }
    ]


def local_workflow_decision(action: str) -> GovernanceDecision:
    """Backwards-compatible wrapper."""
    return full_local_evaluation(action)
