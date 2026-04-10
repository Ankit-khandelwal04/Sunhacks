"""
Cost Monitoring Engine — v4.0

Tracks financial impact of governance decisions:
    - Cost saved: blocked_actions × rate (damage prevented)
    - Cost incurred: warned_actions × monitoring_rate (overhead)
    - Per-agent breakdown
    - Per-chain breakdown
    - Net impact

Financial model:
    INR 69,444 per blocked high-risk event (cost of a data breach avoided)
    INR 6,944  per WARN event (investigation/monitoring overhead)
    INR 694    per ALLOW event (baseline operational cost)
"""

from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional

from app.core.config import COST_PER_HIGH_RISK_EVENT, CURRENCY_SYMBOL

# Constants
COST_PER_BLOCK  = COST_PER_HIGH_RISK_EVENT      # ₹69,444 saved per block
COST_PER_WARN   = COST_PER_HIGH_RISK_EVENT // 10  # ₹6,944 monitoring cost
COST_PER_ALLOW  = COST_PER_HIGH_RISK_EVENT // 100  # ₹694 operational cost
USD_RATE        = 83.5  # 1 USD = 83.5 INR

# ---------------------------------------------------------------------------
# In-memory cost ledger
# ---------------------------------------------------------------------------

# Per-agent cost summary
_agent_costs: Dict[str, Dict] = defaultdict(lambda: {
    "agent_id":     "",
    "block_events": 0,
    "warn_events":  0,
    "allow_events": 0,
    "cost_saved":   0.0,
    "cost_incurred": 0.0,
    "last_updated": None,
})

# Per-chain cost tracking
_chain_costs: Dict[str, Dict] = defaultdict(lambda: {
    "chain_id":     "",
    "events":       0,
    "block_events": 0,
    "cost_saved":   0.0,
    "cost_incurred": 0.0,
})

# Global ledger
_total_cost_saved    = 0.0
_total_cost_incurred = 0.0
_event_count         = 0


def record_cost_event(
    agent_id: str,
    decision: str,
    risk_score: int,
    chain_id: Optional[str] = None,
) -> Dict:
    """
    Record a governance event and compute its financial impact.

    Returns:
        cost_saved    : float (INR)
        cost_incurred : float (INR)
        net_savings   : float (INR saved - cost incurred)
        impact_label  : str (e.g. '₹ 69,444 saved')
    """
    global _total_cost_saved, _total_cost_incurred, _event_count

    _event_count += 1
    cost_saved    = 0.0
    cost_incurred = 0.0

    if decision == "BLOCK":
        # High-risk events: full cost saved (damage prevented)
        cost_saved = float(COST_PER_BLOCK)
        cost_incurred = 0.0
    elif decision == "WARN":
        # Investigation / monitoring cost
        cost_incurred = float(COST_PER_WARN)
        # Partial credit: warn prevented partial damage
        cost_saved = float(COST_PER_WARN) * 0.5
    else:  # ALLOW
        # Baseline operational cost
        cost_incurred = float(COST_PER_ALLOW)
        cost_saved    = 0.0

    net = cost_saved - cost_incurred

    # Record per-agent
    acct = _agent_costs[agent_id]
    acct["agent_id"] = agent_id
    acct["last_updated"] = datetime.utcnow().isoformat()
    if decision == "BLOCK":
        acct["block_events"] += 1
    elif decision == "WARN":
        acct["warn_events"] += 1
    else:
        acct["allow_events"] += 1
    acct["cost_saved"]    += cost_saved
    acct["cost_incurred"] += cost_incurred

    # Record per-chain
    if chain_id:
        chain = _chain_costs[chain_id]
        chain["chain_id"] = chain_id
        chain["events"]   += 1
        if decision == "BLOCK":
            chain["block_events"] += 1
        chain["cost_saved"]    += cost_saved
        chain["cost_incurred"] += cost_incurred

    # Update global
    _total_cost_saved    += cost_saved
    _total_cost_incurred += cost_incurred

    impact_label = _format_impact(cost_saved, cost_incurred, decision)

    return {
        "cost_saved":    round(cost_saved, 2),
        "cost_incurred": round(cost_incurred, 2),
        "net_savings":   round(net, 2),
        "impact_label":  impact_label,
        "currency":      CURRENCY_SYMBOL,
    }


def get_cost_summary() -> Dict:
    """Full cost analytics summary."""
    net = _total_cost_saved - _total_cost_incurred

    top_agents = sorted(
        [dict(v) for v in _agent_costs.values() if v["agent_id"]],
        key=lambda x: x["cost_saved"],
        reverse=True
    )[:10]

    # Format numbers
    for a in top_agents:
        a["cost_saved_fmt"]    = f"{CURRENCY_SYMBOL} {a['cost_saved']:,.0f}"
        a["cost_incurred_fmt"] = f"{CURRENCY_SYMBOL} {a['cost_incurred']:,.0f}"
        a["net_savings"]       = round(a["cost_saved"] - a["cost_incurred"], 2)

    top_chains = sorted(
        [dict(v) for v in _chain_costs.values() if v["chain_id"]],
        key=lambda x: x["cost_saved"],
        reverse=True
    )[:5]

    return {
        "total_events":         _event_count,
        "total_cost_saved":     round(_total_cost_saved, 2),
        "total_cost_incurred":  round(_total_cost_incurred, 2),
        "net_impact":           round(net, 2),
        "roi_percentage":       round((_total_cost_saved / max(_total_cost_incurred, 1)) * 100, 1),
        # Formatted strings
        "total_cost_saved_fmt":    f"{CURRENCY_SYMBOL} {_total_cost_saved:,.0f}",
        "total_cost_incurred_fmt": f"{CURRENCY_SYMBOL} {_total_cost_incurred:,.0f}",
        "net_impact_fmt":          f"{CURRENCY_SYMBOL} {net:,.0f}",
        "total_cost_saved_usd":    f"$ {_total_cost_saved / USD_RATE:,.0f}",
        "net_impact_usd":          f"$ {net / USD_RATE:,.0f}",
        # Breakdowns
        "per_event_rates": {
            "block_saves":     f"{CURRENCY_SYMBOL} {COST_PER_BLOCK:,}",
            "warn_overhead":   f"{CURRENCY_SYMBOL} {COST_PER_WARN:,}",
            "allow_baseline":  f"{CURRENCY_SYMBOL} {COST_PER_ALLOW:,}",
        },
        "top_agents_by_savings": top_agents,
        "top_chains_by_savings": top_chains,
        "currency": CURRENCY_SYMBOL,
    }


def get_agent_cost(agent_id: str) -> Dict:
    """Get cost breakdown for a specific agent."""
    acct = _agent_costs.get(agent_id)
    if not acct or not acct.get("agent_id"):
        return {"agent_id": agent_id, "cost_saved": 0, "cost_incurred": 0, "net_savings": 0,
                "block_events": 0, "warn_events": 0, "allow_events": 0}

    net = acct["cost_saved"] - acct["cost_incurred"]
    return {
        **acct,
        "net_savings":       round(net, 2),
        "cost_saved_fmt":    f"{CURRENCY_SYMBOL} {acct['cost_saved']:,.0f}",
        "cost_incurred_fmt": f"{CURRENCY_SYMBOL} {acct['cost_incurred']:,.0f}",
    }


def _format_impact(saved: float, incurred: float, decision: str) -> str:
    if decision == "BLOCK":
        return f"{CURRENCY_SYMBOL} {saved:,.0f} saved (breach prevented)"
    elif decision == "WARN":
        return f"{CURRENCY_SYMBOL} {incurred:,.0f} monitoring cost"
    return f"{CURRENCY_SYMBOL} {incurred:,.0f} operational cost"
