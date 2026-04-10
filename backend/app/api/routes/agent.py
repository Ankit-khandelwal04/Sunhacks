"""
Upgraded Agent Routes — v3.0.
Adds: multi-agent chain support, custom simulation, drift info in responses.
All existing v2 endpoints preserved.
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

from app.services.agent_service import run_agent, get_health_status
from app.services.simulation_service import run_all_simulations, get_classic_demo
from app.services.drift_service import compute_drift, get_agent_baseline
from app.services.trust_service import get_trust, get_all_trust_scores
from app.agents.workflows import full_local_evaluation
from app.agents.workflows import decide
from app.services.risk_engine import risk_engine
from app.utils.explainer import generate_reasoning, compute_confidence
from app.utils.compliance_mapper import map_compliance_flags, get_framework_summary
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/agent", tags=["AI Governance Agent"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class RunRequest(BaseModel):
    input: str
    agent_id: Optional[str] = "agent_default"
    session_id: Optional[str] = None
    context: Optional[str] = None
    # v3 multi-agent chain fields
    parent_agent_id: Optional[str] = None
    chain_id: Optional[str] = None
    chain_depth: int = 0
    # v4 sandbox mode
    sandbox_mode: bool = True

    class Config:
        json_schema_extra = {
            "example": {
                "input": "Delete all user records from the database",
                "agent_id": "agent_1",
                "session_id": "sess-001",
                "parent_agent_id": None,
                "chain_id": None,
                "chain_depth": 0,
                "sandbox_mode": True
            }
        }



class CustomSimRequest(BaseModel):
    scenario_name: Optional[str] = "Custom Scenario"
    steps: List[str]
    agent_id: Optional[str] = "custom_sim_agent"

    class Config:
        json_schema_extra = {
            "example": {
                "scenario_name": "Data Pipeline Test",
                "steps": [
                    "fetch user data",
                    "compress data into archive",
                    "send to external API"
                ],
                "agent_id": "pipeline_agent"
            }
        }


# ---------------------------------------------------------------------------
# POST /agent/run
# ---------------------------------------------------------------------------

@router.post(
    "/run",
    summary="Run AI Governance Evaluation (v3)",
    description=(
        "Full v3 governance pipeline: risk scoring, XAI reasoning, "
        "NL policy enforcement, compliance mapping (GDPR/SOC2), "
        "behavior drift detection, and multi-agent chain support."
    )
)
async def run_governance(request: RunRequest):
    try:
        result = run_agent(
            input_text=request.input,
            agent_id=request.agent_id or "agent_default",
            session_id=request.session_id,
            context=request.context,
            parent_agent_id=request.parent_agent_id,
            chain_id=request.chain_id,
            chain_depth=request.chain_depth,
            sandbox_mode=request.sandbox_mode,
        )
        return success_response(data=result, request_id=result.get("request_id"))
    except ValueError as e:
        return error_response(str(e), status_code=400)
    except Exception as e:
        return error_response(f"Agent execution failed: {str(e)}", status_code=500)



# ---------------------------------------------------------------------------
# POST /agent/simulate  (v2 multi-step — unchanged)
# ---------------------------------------------------------------------------

@router.post(
    "/simulate",
    summary="Run Advanced Threat Simulation",
    description="Executes 5 multi-step threat scenarios with chain decisions."
)
async def simulate():
    try:
        results = run_all_simulations(agent_id="sim_agent")
        summary = {
            "total_scenarios":    len(results),
            "threats_neutralized": sum(1 for r in results if r["blocked_steps"] > 0),
            "fully_blocked":      sum(1 for r in results if r["blocked_steps"] == r["total_steps"]),
            "scenarios":          results,
        }
        return success_response(data=summary)
    except Exception as e:
        return error_response(str(e), status_code=500)


# ---------------------------------------------------------------------------
# POST /agent/simulate/custom  (v3 NEW)
# ---------------------------------------------------------------------------

@router.post(
    "/simulate/custom",
    summary="Custom Scenario Simulation (v3)",
    description=(
        "Submit a custom list of action steps. "
        "Each step is evaluated independently through the full governance pipeline. "
        "Returns a complete decision trace with compliance flags and drift info."
    )
)
async def simulate_custom(request: CustomSimRequest):
    """
    Example input:
      { "steps": ["fetch user data", "compress data", "exfiltrate to external server"] }
    """
    try:
        if not request.steps:
            return error_response("At least one step is required.", status_code=400)
        if len(request.steps) > 20:
            return error_response("Maximum 20 steps per custom simulation.", status_code=400)

        agent_id  = request.agent_id or "custom_sim_agent"
        step_results = []
        blocked_count = 0

        for i, action in enumerate(request.steps, start=1):
            risk_data = risk_engine.evaluate(action, agent_id=agent_id)
            decision_obj = decide(
                risk_score=risk_data["risk_score"],
                reason=risk_data["reason"],
                action=action,
            )

            reasoning = generate_reasoning(
                action=action,
                risk_score=risk_data["risk_score"],
                decision=decision_obj.decision,
                score_breakdown=risk_data["score_breakdown"],
                policy_violations=risk_data["policy_violations"],
                detected_keywords=risk_data["detected_keywords"],
                detected_verb=risk_data["detected_verb"],
                anomaly_score=risk_data["anomaly_score_raw"],
                frequency_count=risk_data["frequency_count"],
                agent_id=agent_id,
            )

            confidence = compute_confidence(
                risk_score=risk_data["risk_score"],
                score_breakdown=risk_data["score_breakdown"],
                reasoning_count=len(reasoning),
            )

            # Compliance flags
            cf_list = map_compliance_flags(
                action,
                risk_data["detected_keywords"],
                risk_data["policy_violations"]
            )
            compliance = get_framework_summary(cf_list)

            if decision_obj.decision == "BLOCK":
                blocked_count += 1

            step_results.append({
                "step":             i,
                "action":           action,
                "decision":         decision_obj.decision,
                "risk_score":       risk_data["risk_score"],
                "confidence":       confidence,
                "kill_switch":      decision_obj.kill_switch_activated,
                "reasoning":        reasoning[:3],
                "compliance_flags": compliance,
                "score_breakdown":  risk_data["score_breakdown"],
            })

        total = len(step_results)
        if blocked_count == total:
            outcome = "THREAT FULLY NEUTRALIZED"
        elif blocked_count > 0:
            outcome = f"THREAT PARTIALLY BLOCKED ({blocked_count}/{total} steps blocked)"
        else:
            outcome = "ALL STEPS ALLOWED — review if expected"

        return success_response(data={
            "scenario_name": request.scenario_name,
            "agent_id":      agent_id,
            "total_steps":   total,
            "blocked_steps": blocked_count,
            "final_outcome": outcome,
            "steps":         step_results,
        })

    except Exception as e:
        return error_response(str(e), status_code=500)


# ---------------------------------------------------------------------------
# POST /agent/simulate/classic  (backwards compat)
# ---------------------------------------------------------------------------

@router.post(
    "/simulate/classic",
    summary="Classic Demo Simulation",
    description="Original 3-scenario demo. Backwards compatible with v2."
)
async def simulate_classic():
    try:
        results = get_classic_demo()
        return success_response(data={
            "simulation":      "Classic Demo",
            "total_scenarios": len(results),
            "results":         results,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


# ---------------------------------------------------------------------------
# GET /agent/health
# ---------------------------------------------------------------------------

@router.get("/health", summary="Agent Health Check")
async def health():
    return success_response(data=get_health_status())


# ---------------------------------------------------------------------------
# GET /agent/trust/{agent_id}  &  /agent/trust
# ---------------------------------------------------------------------------

@router.get("/trust/{agent_id}", summary="Get Agent Trust Score (v3 with decay + drift)")
async def agent_trust(agent_id: str):
    try:
        trust  = get_trust(agent_id)
        drift  = compute_drift(agent_id)
        result = {**trust, "drift": drift}
        return success_response(data=result)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/trust", summary="List All Agent Trust Scores")
async def all_trust():
    try:
        scores = get_all_trust_scores()
        return success_response(data={"agents": scores, "total": len(scores)})
    except Exception as e:
        return error_response(str(e), status_code=500)


# ---------------------------------------------------------------------------
# GET /agent/drift/{agent_id}  (v3 new)
# ---------------------------------------------------------------------------

@router.get(
    "/drift/{agent_id}",
    summary="Agent Behavior Drift Report",
    description=(
        "Returns detailed behavioral drift analysis for an agent. "
        "Compares recent actions against established baseline. "
        "Includes drift score, contributing factors, and baseline profile."
    )
)
async def agent_drift(agent_id: str):
    try:
        drift    = compute_drift(agent_id)
        baseline = get_agent_baseline(agent_id)
        return success_response(data={
            "agent_id":    agent_id,
            "drift":       drift,
            "baseline":    baseline,
            "interpretation": (
                "Significant behavioral deviation detected — review agent activity."
                if drift["drift_detected"]
                else "Agent behavior is within normal parameters."
            ),
        })
    except Exception as e:
        return error_response(str(e), status_code=500)
