"""
/agents — Agent registration, management, simulation endpoints.

POST  /agents                    → Register a new agent
GET   /agents                    → List all agents
POST  /agents/simulate           → Run a threat simulation scenario
GET   /agents/scenarios          → List available simulation scenarios
GET   /agents/{agent_id}         → Get agent details
PUT   /agents/{agent_id}         → Update agent info
POST  /agents/{agent_id}/block   → Activate kill-switch
POST  /agents/{agent_id}/unblock → Deactivate kill-switch
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_db, pagination_params
from app.schemas.agent_schema import (
    AgentCreate,
    AgentListResponse,
    AgentResponse,
    AgentUpdate,
)
from app.services import agent_service
from app.services import simulation_service
from app.utils.response import success_response

router = APIRouter(prefix="/agents", tags=["Agents"])


# ── Simulation schemas (local to this route) ─────────────────────

class SimulationRequest(BaseModel):
    scenario: str = Field(
        ...,
        description="Scenario ID to simulate",
        examples=["data_exfiltration"],
    )
    agent_id: str = Field(
        "SIM-AGENT",
        description="Agent ID to use in simulation",
    )


# ── Registration ─────────────────────────────────────────────────

@router.post(
    "",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register agent",
)
def register(payload: AgentCreate, db: Session = Depends(get_db)):
    try:
        agent = agent_service.register_agent(db, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )
    return agent


@router.get("", response_model=AgentListResponse, summary="List agents")
def list_agents(
    pagination: dict = Depends(pagination_params),
    db: Session = Depends(get_db),
):
    total, agents = agent_service.get_agents(db, **pagination)
    return AgentListResponse(total=total, agents=agents)


# ── Simulation (MUST be before /{agent_id} to avoid path conflict) ─

@router.post("/simulate", summary="Run threat simulation")
def simulate(payload: SimulationRequest, db: Session = Depends(get_db)):
    """
    Simulate a multi-step threat scenario through the platform's
    policy engine and risk logic — WITHOUT persisting any data.

    Available scenarios: data_exfiltration, privilege_escalation,
    api_abuse, data_poisoning, unauthorized_tool_access.
    """
    result = simulation_service.run_simulation(
        db, scenario_id=payload.scenario, agent_id=payload.agent_id
    )
    if result is None:
        available = [s["id"] for s in simulation_service.list_scenarios()]
        raise HTTPException(
            status_code=404,
            detail=f"Scenario '{payload.scenario}' not found. Available: {available}",
        )
    return success_response(result)


@router.get("/scenarios", summary="List simulation scenarios")
def list_scenarios():
    """Return metadata for all available simulation scenarios."""
    return success_response(simulation_service.list_scenarios())


# ── Agent CRUD (path-parameterized routes AFTER literal routes) ──

@router.get("/{agent_id}", response_model=AgentResponse, summary="Get agent")
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = agent_service.get_agent_by_agent_id(db, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.put("/{agent_id}", response_model=AgentResponse, summary="Update agent")
def update(agent_id: str, payload: AgentUpdate, db: Session = Depends(get_db)):
    agent = agent_service.update_agent(db, agent_id, payload)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.post(
    "/{agent_id}/block",
    response_model=AgentResponse,
    summary="Block agent (kill-switch)",
)
def block(agent_id: str, db: Session = Depends(get_db)):
    """Manually activate the kill-switch for an agent."""
    agent = agent_service.block_agent(db, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.post(
    "/{agent_id}/unblock",
    response_model=AgentResponse,
    summary="Unblock agent",
)
def unblock(agent_id: str, db: Session = Depends(get_db)):
    """Manually deactivate the kill-switch for an agent."""
    agent = agent_service.unblock_agent(db, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent
