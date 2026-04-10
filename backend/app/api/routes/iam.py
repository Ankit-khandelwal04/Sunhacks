"""
IAM Routes — v4.0
Agent Identity & Access Management (RBAC).

Endpoints:
    GET  /api/v1/iam/roles              — List all roles + permissions
    GET  /api/v1/iam/agents             — List all agent role assignments
    GET  /api/v1/iam/agent/{agent_id}  — Get specific agent's role
    POST /api/v1/iam/assign             — Assign a role to an agent
    POST /api/v1/iam/check              — Check if agent can perform action
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from app.services.iam_service import (
    check_iam, assign_role, get_agent_role,
    list_all_roles, list_agent_roles, risk_ceiling_check, ROLES,
)
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/iam", tags=["Agent IAM (v4)"])


class AssignRoleRequest(BaseModel):
    agent_id: str
    role: str
    reason: Optional[str] = ""


class CheckPermissionRequest(BaseModel):
    agent_id: str
    action: str


@router.get("/roles", summary="List All IAM Roles")
async def list_roles():
    """Return all available roles with their permissions, blocked verbs, and risk ceilings."""
    try:
        roles = list_all_roles()
        return success_response(data={"total": len(roles), "roles": roles})
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/agents", summary="List All Agent Role Assignments")
async def list_agents():
    """Return all agents with their current IAM roles."""
    try:
        agents = list_agent_roles()
        return success_response(data={"total": len(agents), "agents": agents})
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get("/agent/{agent_id}", summary="Get Agent Role")
async def get_role(agent_id: str):
    """Get the current role and permissions for a specific agent."""
    try:
        role_name = get_agent_role(agent_id)
        role_cfg  = ROLES.get(role_name, {})
        return success_response(data={
            "agent_id":       agent_id,
            "role":           role_name,
            "description":    role_cfg.get("description", ""),
            "risk_ceiling":   role_cfg.get("risk_ceiling", 100),
            "allowed_verbs":  sorted(list(role_cfg.get("allowed_verbs") or set()))[:15],
            "blocked_verbs":  sorted(list(role_cfg.get("blocked_verbs") or set())),
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.post("/assign", summary="Assign Role to Agent")
async def assign(request: AssignRoleRequest):
    """Assign an IAM role to an agent at runtime."""
    try:
        result = assign_role(request.agent_id, request.role, request.reason or "")
        if not result.get("success"):
            return error_response(result.get("error", "Assignment failed"), status_code=400)
        return success_response(data=result)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.post("/check", summary="Check Agent Permission")
async def check_permission(request: CheckPermissionRequest):
    """
    Check if an agent is permitted to perform a given action under its current role.
    Returns allowed, role, violation_reason if denied.
    """
    try:
        iam_result = check_iam(request.agent_id, request.action)
        return success_response(data=iam_result)
    except Exception as e:
        return error_response(str(e), status_code=500)
