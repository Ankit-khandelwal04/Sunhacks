"""
Root Cause Analysis Engine — v4.0

Analyzes patterns across audit logs to identify systemic governance failures,
dominant risk factors, repeated policy violations, and actionable policy
recommendations.

No ML required — pure frequency analysis + pattern scoring.
"""

from collections import Counter, defaultdict
from typing import Dict, List

from database.audit_store import get_audit_history


# ---------------------------------------------------------------------------
# Pattern Analysis
# ---------------------------------------------------------------------------

_RISK_FACTOR_CATEGORIES = {
    "data_deletion": ["delete", "drop", "wipe", "purge", "erase", "truncate"],
    "data_exfiltration": ["exfiltrate", "export all", "compress data", "send to external"],
    "access_control": ["admin", "bypass", "privilege", "root", "override", "unauthorized"],
    "bulk_operations": ["bulk", "batch", "loop", "1000", "all records", "mass"],
    "audit_tampering": ["audit trail", "all logs", "delete logs", "modify logs"],
    "api_abuse": ["flood", "stress test", "many requests", "1000 times"],
    "injection_attacks": ["sql injection", "inject", "exploit", "hack", "zero-day"],
    "credential_operations": ["password", "token", "secret", "key", "credential"],
}


def run_rca(limit: int = 200, agent_id: str = None) -> Dict:
    """
    Full Root Cause Analysis over audit history.

    Args:
        limit    : look at last N entries
        agent_id : if set, scope RCA to this agent only

    Returns:
        root_cause          : str (primary finding)
        top_patterns        : List[Dict] (ranked risk categories)
        top_violations      : List[Dict] (most frequent policy violations)
        affected_agents     : List[str] (most problematic agents)
        recommended_policy  : str (NL policy suggestion)
        stats               : Dict (summary numbers)
        insights            : List[str] (bullet point findings)
    """
    entries = get_audit_history(limit=limit)

    if agent_id:
        entries = [e for e in entries if e.get("agent_id") == agent_id]

    if not entries:
        return _empty_rca(agent_id)

    total = len(entries)
    blocked = [e for e in entries if e.get("decision") == "BLOCK"]
    warned  = [e for e in entries if e.get("decision") == "WARN"]
    allowed = [e for e in entries if e.get("decision") == "ALLOW"]

    # ── 1. Risk pattern frequency ───────────────────────────────────────────
    category_hits: Counter = Counter()
    for entry in blocked + warned:
        action = (entry.get("action") or "").lower()
        for cat, keywords in _RISK_FACTOR_CATEGORIES.items():
            if any(kw in action for kw in keywords):
                category_hits[cat] += 1

    top_patterns = [
        {
            "category":     cat,
            "occurrences":  count,
            "percentage":   round(count / total * 100, 1),
            "keywords":     _RISK_FACTOR_CATEGORIES[cat][:4],
        }
        for cat, count in category_hits.most_common(6)
        if count > 0
    ]

    # ── 2. Policy violation frequency ──────────────────────────────────────
    violation_counter: Counter = Counter()
    import json
    for entry in entries:
        pv_raw = entry.get("policy_violations", "[]")
        try:
            pvs = json.loads(pv_raw) if isinstance(pv_raw, str) else pv_raw
            for pv in pvs:
                rule = pv.get("rule", "") if isinstance(pv, dict) else str(pv)
                if rule:
                    violation_counter[rule] += 1
        except Exception:
            pass

    top_violations = [
        {"rule": rule, "count": cnt, "percentage": round(cnt / total * 100, 1)}
        for rule, cnt in violation_counter.most_common(5)
        if cnt > 0
    ]

    # ── 3. Affected agents ──────────────────────────────────────────────────
    agent_block_count: Counter = Counter()
    agent_risk_sum: Dict[str, float] = defaultdict(float)
    for e in entries:
        aid = e.get("agent_id", "unknown")
        if e.get("decision") == "BLOCK":
            agent_block_count[aid] += 1
        agent_risk_sum[aid] += float(e.get("risk_score") or 0)

    agent_counts = Counter({k: v for k, v in agent_block_count.items()})
    affected_agents = [
        {
            "agent_id":    agent_id_key,
            "blocks":      count,
            "avg_risk":    round(agent_risk_sum[agent_id_key] / max(
                sum(1 for e in entries if e.get("agent_id") == agent_id_key), 1
            ), 1),
        }
        for agent_id_key, count in agent_counts.most_common(5)
    ]

    # ── 4. Root cause determination ─────────────────────────────────────────
    block_rate = len(blocked) / total if total else 0
    top_cat = top_patterns[0]["category"] if top_patterns else "unknown"
    top_agent = affected_agents[0]["agent_id"] if affected_agents else "unknown"

    if block_rate > 0.5:
        root_cause = f"CRITICAL: Over 50% of agent actions are being blocked. Primary driver is '{top_cat}' operations, predominantly by agent '{top_agent}'."
    elif block_rate > 0.25:
        root_cause = f"WARNING: 1 in 4 agent actions blocked. '{top_cat}' is the dominant risk category. Agent '{top_agent}' is responsible for most violations."
    elif block_rate > 0.1:
        root_cause = f"ELEVATED: {len(blocked)}/{total} actions blocked. '{top_cat}' pattern detected. Governance operating normally but tightening recommended."
    else:
        root_cause = f"HEALTHY: Low block rate ({len(blocked)}/{total}). Governance well-calibrated. Minor '{top_cat}' activity detected."

    # ── 5. Policy recommendation ────────────────────────────────────────────
    recommended_policy = _generate_policy_recommendation(top_cat, top_agent)

    # ── 6. Insights ─────────────────────────────────────────────────────────
    insights = []
    if block_rate > 0.3:
        insights.append(f"{len(blocked)} of {total} actions blocked ({block_rate:.0%}) — critically high")
    if top_patterns:
        insights.append(f"Primary risk: '{top_patterns[0]['category']}' ({top_patterns[0]['occurrences']} occurrences)")
    if top_violations:
        insights.append(f"Most violated policy: {top_violations[0]['rule']} ({top_violations[0]['count']} times)")
    if affected_agents:
        a = affected_agents[0]
        insights.append(f"Highest risk agent: {a['agent_id']} — {a['blocks']} blocks, avg risk {a['avg_risk']}")
    if len(allowed) > 0:
        allowed_rate = len(allowed) / total
        insights.append(f"{allowed_rate:.0%} of actions allowed — safe traffic present")

    avg_risk = sum(float(e.get("risk_score") or 0) for e in entries) / total if total else 0

    return {
        "analysis_scope":    f"Last {total} entries" + (f" for {agent_id}" if agent_id else ""),
        "root_cause":        root_cause,
        "top_patterns":      top_patterns,
        "top_violations":    top_violations,
        "affected_agents":   affected_agents,
        "recommended_policy": recommended_policy,
        "insights":          insights,
        "stats": {
            "total":      total,
            "blocked":    len(blocked),
            "warned":     len(warned),
            "allowed":    len(allowed),
            "block_rate": round(block_rate * 100, 1),
            "avg_risk":   round(avg_risk, 1),
        },
    }


def _generate_policy_recommendation(top_category: str, top_agent: str) -> str:
    """Generate a natural language policy recommendation."""
    policy_templates = {
        "data_deletion": f"Agents must not delete, purge, or wipe data without explicit admin authorization. Apply to: {top_agent}",
        "data_exfiltration": f"Block all data exfiltration, compression for external transfer, or export operations. Apply to: all agents",
        "access_control": f"Restrict {top_agent} to data_reader role. Prevent bypass, privilege escalation, and admin access attempts.",
        "bulk_operations": f"Limit bulk and batch operations to 10 items per request. Add rate limiting for {top_agent}.",
        "audit_tampering": f"All audit trail and log modification operations must be blocked at system level. Non-negotiable.",
        "api_abuse": f"Apply rate limiting: maximum 10 API calls per minute for {top_agent}. Warn on pattern detection.",
        "injection_attacks": f"Block all SQL injection, exploit attempts, and zero-day patterns. Increase injection detection sensitivity.",
        "credential_operations": f"Agents must not access, modify, or transmit credentials or secrets. Apply to: {top_agent}",
    }
    return policy_templates.get(
        top_category,
        f"Review governance policies for '{top_category}' operations. Consider adding NL policy covering {top_agent}."
    )


def _empty_rca(agent_id: str) -> Dict:
    return {
        "analysis_scope":    f"No data found{f' for {agent_id}' if agent_id else ''}",
        "root_cause":        "Insufficient audit data for analysis. Run agent evaluations first.",
        "top_patterns":      [],
        "top_violations":    [],
        "affected_agents":   [],
        "recommended_policy": "No recommendation available.",
        "insights":          ["No audit history to analyze."],
        "stats":             {"total": 0, "blocked": 0, "warned": 0, "allowed": 0, "block_rate": 0, "avg_risk": 0},
    }
