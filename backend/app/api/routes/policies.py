"""
Policy-as-Code API Routes — v3.0.
POST /api/v1/policies/nl       — Define a natural-language policy
GET  /api/v1/policies/nl       — List all NL policies
GET  /api/v1/policies/nl/{id}  — Get single policy
DELETE /api/v1/policies/nl/{id} — Deactivate a policy
POST /api/v1/policies/nl/evaluate — Test a policy against an action
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict

from app.services.policy_parser import (
    add_policy, list_policies, get_policy,
    deactivate_policy, evaluate_nl_policies,
)
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/policies", tags=["Policy-as-Code"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class NLPolicyCreate(BaseModel):
    name: str
    policy: str
    metadata: Optional[Dict] = None

    class Config:
        json_schema_extra = {
            "example": {
                "name": "No Financial Data After Hours",
                "policy": "Agents must not access financial data after 6 PM",
                "metadata": {"author": "security_team", "category": "data_access"}
            }
        }


class PolicyEvaluateRequest(BaseModel):
    action: str
    agent_id: Optional[str] = "test_agent"

    class Config:
        json_schema_extra = {
            "example": {
                "action": "access payment API with financial data",
                "agent_id": "agent_1"
            }
        }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/nl",
    summary="Define Natural Language Policy",
    description=(
        "Parse and store a natural-language governance policy. "
        "The system automatically extracts: constraint type, time window, "
        "data sensitivity, target scope, and numeric limits."
    )
)
async def create_nl_policy(request: NLPolicyCreate):
    """
    Example policies:
    - "Agents must not access financial data after 6 PM"
    - "Block any external API calls with sensitive data"
    - "Limit token usage to 500 per session"
    - "Warn when agents delete database records"
    """
    try:
        if not request.policy.strip():
            return error_response("Policy text cannot be empty", status_code=422)

        result = add_policy(
            name=request.name,
            nl_text=request.policy,
            metadata=request.metadata
        )
        return success_response(data=result, status_code=201)
    except ValueError as e:
        return error_response(str(e), status_code=400)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/nl",
    summary="List NL Policies",
    description="Returns all active natural-language governance policies."
)
async def list_nl_policies(active_only: bool = True):
    try:
        policies = list_policies(active_only=active_only)
        return success_response(data={
            "total":    len(policies),
            "policies": policies,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/nl/{policy_id}",
    summary="Get NL Policy",
    description="Retrieve a single policy by its ID."
)
async def get_nl_policy(policy_id: str):
    try:
        policy = get_policy(policy_id)
        if not policy:
            return error_response(f"Policy '{policy_id}' not found", status_code=404)
        return success_response(data=policy)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.delete(
    "/nl/{policy_id}",
    summary="Deactivate NL Policy",
    description="Soft-delete a policy (sets active=False). Policy remains in DB for audit purposes."
)
async def delete_nl_policy(policy_id: str):
    try:
        success = deactivate_policy(policy_id)
        if not success:
            return error_response(f"Policy '{policy_id}' not found", status_code=404)
        return success_response(data={"deactivated": True, "policy_id": policy_id})
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.post(
    "/nl/evaluate",
    summary="Test Policy Against Action",
    description=(
        "Evaluate an action against all active NL policies. "
        "Useful for testing policies before enforcement."
    )
)
async def evaluate_action_against_policies(request: PolicyEvaluateRequest):
    """
    Test whether an action triggers any active NL policies.
    Returns list of matched policies and their constraints.
    """
    try:
        result = evaluate_nl_policies(request.action, agent_id=request.agent_id or "test_agent")
        return success_response(data={
            "action":           request.action,
            "agent_id":         request.agent_id,
            "applied_policies": result["applied_policies"],
            "violations":       result["violations"],
            "nl_constraint":    result["nl_constraint"],
            "policy_names":     result["nl_policy_names"],
            "summary":          (
                f"{len(result['violations'])} policy violation(s) detected. "
                f"Enforcement: {result['nl_constraint']}"
                if result["violations"]
                else "No active policies violated."
            ),
        })
    except Exception as e:
        return error_response(str(e), status_code=500)
