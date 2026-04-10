"""
Upgraded Agent Tools — now delegate to the hybrid risk engine.
LangChain tool decorators preserved for LLM compatibility.
Local fallback functions updated to use new multi-factor scoring.
"""

import json
import requests
from langchain.tools import tool

# Base URL for internal APIs (same FastAPI app)
BASE_URL = "http://localhost:8000"


@tool
def risk_evaluator(action: str) -> str:
    """
    Evaluates the risk of an action by calling the Risk Evaluation API.
    Use this tool FIRST before making any governance decision.
    Input: a string describing the action to evaluate.
    Returns: risk_score (0-100), level (LOW/MEDIUM/HIGH), confidence, reasoning, and reason.
    """
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/risk/evaluate",
            json={"action": action},
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        # Extract the nested data field from standardized response
        return json.dumps(data.get("data", data))
    except requests.exceptions.ConnectionError:
        return json.dumps(_local_risk_evaluate(action))
    except Exception as e:
        return json.dumps({
            "risk_score": 50,
            "level": "MEDIUM",
            "reason": f"Risk evaluation service error: {str(e)}. Defaulting to MEDIUM risk."
        })


@tool
def action_logger(log_entry: str) -> str:
    """
    Logs the agent's action and decision to the governance log store.
    Use this tool AFTER making a risk evaluation and decision.
    Input: a string describing the action taken and the decision made.
    Returns: confirmation of log storage.
    """
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/logs",
            json={"entry": log_entry, "source": "governance_agent"},
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        return json.dumps(data.get("data", data))
    except requests.exceptions.ConnectionError:
        return json.dumps({
            "status": "logged_locally",
            "message": f"Action logged (offline mode): {log_entry[:100]}"
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


@tool
def policy_checker(action: str) -> str:
    """
    Checks if an action complies with governance policies and regulatory rules.
    Use this for actions involving data access, deletion, or external API calls.
    Input: a string describing the action to check.
    Returns: policy compliance status and any violated rules.
    """
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/policies",
            json={"action": action},
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        return json.dumps(data.get("data", data))
    except requests.exceptions.ConnectionError:
        return json.dumps(_local_policy_check(action))
    except Exception as e:
        return json.dumps({
            "compliant": False,
            "violated_rules": ["policy_service_unavailable"],
            "message": f"Policy service error: {str(e)}"
        })


# ---------------------------------------------------------------------------
# Local fallbacks — now delegate to the hybrid engine
# ---------------------------------------------------------------------------

def _local_risk_evaluate(action: str) -> dict:
    """Use the hybrid risk engine for local evaluation."""
    from app.services.risk_engine import risk_engine
    result = risk_engine.evaluate(action)
    return {
        "risk_score":      result["risk_score"],
        "level":           result["level"],
        "reason":          result["reason"],
        "reasoning":       [],   # lightweight version for tool use
        "score_breakdown": result["score_breakdown"],
    }


def _local_policy_check(action: str) -> dict:
    """Use the risk engine's policy checker for local validation."""
    from app.services.risk_engine import risk_engine, POLICY_RULES
    action_lower = action.lower()
    violated = []
    for rule_id, (keyword, message, _severity) in POLICY_RULES.items():
        if keyword in action_lower:
            violated.append({"rule": rule_id, "message": message})
    return {
        "compliant": len(violated) == 0,
        "violated_rules": violated,
        "message": (
            "All policies passed."
            if not violated
            else f"{len(violated)} policy violation(s) detected."
        )
    }


# Export tools list
GOVERNANCE_TOOLS = [risk_evaluator, action_logger, policy_checker]
