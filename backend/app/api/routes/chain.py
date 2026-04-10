"""
Multi-Agent Chain Tracking — GET /api/v1/agents/chain/{chain_id}
Returns the full interaction graph for a multi-agent workflow.
"""

from fastapi import APIRouter, Query
from typing import Optional

from database.audit_store import get_chain_entries, get_audit_history
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/agents", tags=["Multi-Agent Chains"])


@router.get(
    "/chain/{chain_id}",
    summary="Get Agent Interaction Chain",
    description=(
        "Returns the full parent-child interaction graph for a multi-agent workflow. "
        "Shows call chain, depth levels, risk propagation, and decision at each step."
    )
)
async def get_chain(chain_id: str):
    """
    Retrieve a complete agent interaction chain.

    Each node shows:
    - agent_id, parent_agent_id, chain_depth
    - action taken, risk score, decision
    - compliance flags, kill_switch status

    The response includes an aggregate view of risk propagation across the chain.
    """
    try:
        entries = get_chain_entries(chain_id=chain_id)

        if not entries:
            return error_response(f"No chain found with id '{chain_id}'", status_code=404)

        # Build interaction graph nodes
        nodes = [
            {
                "depth":           e.get("chain_depth", 0),
                "agent_id":        e["agent_id"],
                "parent_agent_id": e.get("parent_agent_id"),
                "action":          e["action"],
                "risk_score":      e["risk_score"],
                "decision":        e["decision"],
                "confidence":      e.get("confidence", 0.5),
                "kill_switch":     bool(e.get("kill_switch")),
                "compliance_flags": e.get("compliance_flags", []),
                "timestamp":       e["timestamp"],
            }
            for e in entries
        ]

        # Chain-level risk propagation analysis
        risk_scores = [n["risk_score"] for n in nodes]
        decisions   = [n["decision"] for n in nodes]
        max_risk    = max(risk_scores) if risk_scores else 0
        avg_risk    = round(sum(risk_scores) / len(risk_scores), 1) if risk_scores else 0
        has_block   = "BLOCK" in decisions
        chain_outcome = "BLOCKED" if has_block else ("WARNED" if "WARN" in decisions else "ALLOWED")

        # Unique agents involved
        agents_involved = list({n["agent_id"] for n in nodes})

        return success_response(data={
            "chain_id":        chain_id,
            "total_nodes":     len(nodes),
            "max_depth":       max(n["depth"] for n in nodes),
            "agents_involved": agents_involved,
            "chain_outcome":   chain_outcome,
            "max_risk_score":  max_risk,
            "avg_risk_score":  avg_risk,
            "has_kill_switch": has_block,
            "nodes":           nodes,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/chains",
    summary="List All Agent Chains",
    description="Returns a summary list of all known multi-agent interaction chains."
)
async def list_chains(limit: int = Query(20, ge=1, le=100)):
    """List recent multi-agent chain IDs and their outcomes."""
    try:
        # Get entries that have a chain_id
        all_entries = get_audit_history(limit=500)
        chain_map = {}
        for e in all_entries:
            cid = e.get("chain_id")
            if not cid:
                continue
            if cid not in chain_map:
                chain_map[cid] = {
                    "chain_id":   cid,
                    "agents":     set(),
                    "steps":      0,
                    "max_risk":   0,
                    "has_block":  False,
                    "started":    e["timestamp"],
                }
            chain_map[cid]["agents"].add(e["agent_id"])
            chain_map[cid]["steps"] += 1
            chain_map[cid]["max_risk"] = max(chain_map[cid]["max_risk"], e["risk_score"])
            if e["decision"] == "BLOCK":
                chain_map[cid]["has_block"] = True

        chains = [
            {
                "chain_id":    v["chain_id"],
                "agents":      list(v["agents"]),
                "steps":       v["steps"],
                "max_risk":    v["max_risk"],
                "outcome":     "BLOCKED" if v["has_block"] else "ALLOWED",
                "started":     v["started"],
            }
            for v in list(chain_map.values())[:limit]
        ]

        return success_response(data={
            "total_chains": len(chains),
            "chains":       chains,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)
