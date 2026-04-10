"""
Analytics Routes — v4.0
Root Cause Analysis, Predictive Forecasting, Cost Monitoring.

New endpoints:
    GET  /api/v1/analytics/rca              — Full RCA report
    GET  /api/v1/analytics/rca/{agent_id}  — Agent-specific RCA
    GET  /api/v1/analytics/patterns         — Risk pattern trends
    GET  /api/v1/predict                    — Forecasts for all agents
    GET  /api/v1/predict/{agent_id}         — Single agent forecast
    GET  /api/v1/cost                       — Full cost analytics
    GET  /api/v1/cost/{agent_id}            — Per-agent cost breakdown
"""

from fastapi import APIRouter
from typing import Optional

from app.services.rca_engine import run_rca
from app.services.prediction_engine import predict_agent_risk, predict_all_agents
from app.services.cost_engine import get_cost_summary, get_agent_cost
from app.services.trust_service import get_trust, get_all_trust_scores
from app.services.drift_service import compute_drift
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1", tags=["Analytics & Intelligence (v4)"])


# ─── Root Cause Analysis ──────────────────────────────────────────────────────

@router.get("/analytics/rca", summary="Full Root Cause Analysis Report")
async def rca_full(limit: int = 200):
    """Analyze last N audit entries and identify systemic governance failures."""
    try:
        result = run_rca(limit=limit)
        return success_response(data=result)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/analytics/rca/{agent_id}", summary="Agent-Specific RCA")
async def rca_for_agent(agent_id: str, limit: int = 100):
    """Root cause analysis scoped to a single agent."""
    try:
        result = run_rca(limit=limit, agent_id=agent_id)
        return success_response(data=result)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/analytics/patterns", summary="Risk Pattern Trends")
async def risk_patterns(limit: int = 100):
    """Return aggregated risk pattern statistics across the audit trail."""
    try:
        result = run_rca(limit=limit)
        return success_response(data={
            "top_patterns":  result["top_patterns"],
            "top_violations": result["top_violations"],
            "stats":         result["stats"],
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


# ─── Predictive Forecasting ───────────────────────────────────────────────────

@router.get("/predict", summary="Risk Forecasts for All Agents")
async def predict_all():
    """Generate LIKELY_SAFE / AT_RISK / LIKELY_BLOCK forecasts for all tracked agents."""
    try:
        all_trust = get_all_trust_scores()
        trust_map = {t["agent_id"]: t["trust_score"] for t in all_trust}
        # Get drift for each agent
        drift_map = {}
        for agent_id in trust_map:
            try:
                d = compute_drift(agent_id)
                drift_map[agent_id] = d
            except Exception:
                drift_map[agent_id] = {"drift_score": 0.0, "trend": "STABLE"}

        predictions = predict_all_agents(trust_map, drift_map)
        return success_response(data={
            "total_agents": len(predictions),
            "likely_block": sum(1 for p in predictions if p["prediction"] == "LIKELY_BLOCK"),
            "at_risk":      sum(1 for p in predictions if p["prediction"] == "AT_RISK"),
            "likely_safe":  sum(1 for p in predictions if p["prediction"] == "LIKELY_SAFE"),
            "predictions":  predictions,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/predict/{agent_id}", summary="Risk Forecast for Specific Agent")
async def predict_agent(agent_id: str):
    """Predict the risk level of this agent's next action."""
    try:
        trust_data  = get_trust(agent_id)
        drift_data  = compute_drift(agent_id)
        prediction  = predict_agent_risk(
            agent_id,
            trust_score=trust_data.get("trust_score", 100.0),
            drift_score=drift_data.get("drift_score", 0.0),
            drift_trend=drift_data.get("trend", "STABLE"),
        )
        return success_response(data=prediction)
    except Exception as e:
        return error_response(str(e), status_code=500)


# ─── Cost Monitoring ──────────────────────────────────────────────────────────

@router.get("/cost", summary="Full Cost Analytics Dashboard")
async def cost_summary():
    """Financial impact of all governance decisions — INR + USD breakdown."""
    try:
        summary = get_cost_summary()
        return success_response(data=summary)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/cost/{agent_id}", summary="Per-Agent Cost Breakdown")
async def agent_cost(agent_id: str):
    """Financial impact breakdown for a specific agent."""
    try:
        cost = get_agent_cost(agent_id)
        return success_response(data=cost)
    except Exception as e:
        return error_response(str(e), status_code=500)
