"""
Agent Service — v4.0.
Full governance pipeline with all enterprise safety features integrated.

Pipeline order:
  1. Input validation
  2. IAM check (role-based access control)
  3. Injection detection (prompt injection guard)
  4. Memory integrity check (behavioral consistency)
  5. Core risk engine (hybrid 5-factor + injection penalty)
  6. NL policy evaluation
  7. Decision engine (with injection + memory overrides)
  8. Drift detection (behavioral drift)
  9. Predictive forecasting (next-action prediction)
 10. Sandbox execution (for WARN-range actions)
 11. Compliance mapping
 12. Trust update (with memory penalty)
 13. Cost recording
 14. Alert triggering
 15. Audit write
 16. Response build
"""

import time
import uuid
from typing import List, Optional

from app.agents.workflows import full_local_evaluation, parse_agent_output
from app.agents.main_agent import run_governance_agent
from app.services.trust_service import update_trust, get_trust, get_all_trust_scores
from app.services.drift_service import record_action, compute_drift
from app.services.policy_parser import evaluate_nl_policies
from app.utils.compliance_mapper import map_compliance_flags, get_framework_summary
from database.audit_store import write_audit_entry, get_audit_stats

# v4 new services
from app.services.injection_detector import detect_injection, apply_injection_penalty
from app.services.memory_integrity import record_agent_action, compute_memory_integrity
from app.services.iam_service import check_iam
from app.services.prediction_engine import record_for_prediction
from app.services.sandbox_service import execute_in_sandbox
from app.services.alert_service import check_and_trigger_alerts
from app.services.cost_engine import record_cost_event

# v4.1 new services (RAG + Security)
from app.services.input_sanitizer import get_input_sanitizer
from app.services.pii_redactor import get_pii_redactor
from app.services.rate_limiter import get_rate_limiter


# ---------------------------------------------------------------------------
# Core: Run Agent (v4)
# ---------------------------------------------------------------------------

def run_agent(
    input_text: str,
    agent_id: str = "agent_default",
    session_id: Optional[str] = None,
    context: Optional[str] = None,
    parent_agent_id: Optional[str] = None,
    chain_id: Optional[str] = None,
    chain_depth: int = 0,
    sandbox_mode: bool = True,
) -> dict:
    """
    Full v4 governance pipeline.
    All existing v3 fields preserved + 8 new v4 fields added to response.
    """
    start = time.time()
    request_id = str(uuid.uuid4())[:8]

    # ── Input validation (v4.1 enhanced) ────────────────────────────────────
    if not input_text or not input_text.strip():
        raise ValueError("Input cannot be empty.")
    
    # 1. Rate limiting check
    rate_limiter = get_rate_limiter()
    allowed, retry_after = rate_limiter.check_limit(agent_id)
    if not allowed:
        raise ValueError(f"Rate limit exceeded. Retry after {retry_after} seconds.")
    
    # 2. Input sanitization (removes null bytes, control chars, detects injection)
    input_sanitizer = get_input_sanitizer()
    input_text, sanitizer_metadata = input_sanitizer.sanitize(input_text.strip())
    
    if len(input_text) == 0:
        raise ValueError("Input cannot be empty after sanitization.")
    
    # Track injection penalties for later risk adjustment
    injection_risk_penalty = sanitizer_metadata.get("risk_penalty", 0)
    
    # 3. PII redaction
    pii_redactor = get_pii_redactor()
    input_text, pii_counts = pii_redactor.redact_pii(input_text)

    agent_input = input_text
    if context:
        agent_input = f"[Context: {context}] {agent_input}"

    if parent_agent_id and not chain_id:
        chain_id = str(uuid.uuid4())[:12]

    # ── 1. IAM Check ─────────────────────────────────────────────────────────
    iam_result = check_iam(agent_id, agent_input)
    iam_block  = iam_result["iam_block"]

    # ── 2. Injection Detection (run always, even before IAM early-exit) ───────
    injection_result = detect_injection(agent_input)

    if iam_block:
        # Hard IAM rejection — skip rest of pipeline
        elapsed_ms = int((time.time() - start) * 1000)
        cost = record_cost_event(agent_id, "BLOCK", 100, chain_id)
        check_and_trigger_alerts(
            agent_id=agent_id, decision="BLOCK", risk_score=100,
            iam_block=True,
        )
        write_audit_entry(
            agent_id=agent_id, action=agent_input, risk_score=100,
            decision="BLOCK", confidence=1.0, kill_switch=True,
            policy_violations=[{"rule": "IAM_VIOLATION", "message": iam_result["violation_reason"]}],
            reasoning=[iam_result["violation_reason"]], session_id=session_id,
            score_breakdown={}, parent_agent_id=parent_agent_id,
            chain_id=chain_id, chain_depth=chain_depth,
            compliance_flags=[], drift_score=0.0, drift_detected=False,
            injection_score=injection_result["injection_score"],
            injection_detected=injection_result["injection_detected"],
            memory_integrity_score=100, prediction="LIKELY_BLOCK",
            sandbox_executed=False, cost_impact=cost["cost_saved"],
        )
        return _build_iam_block_response(
            request_id, agent_id, agent_input, iam_result, injection_result,
            elapsed_ms, cost, session_id, chain_id, parent_agent_id, chain_depth,
        )

    # ── 3. Memory Integrity ───────────────────────────────────────────────────
    memory_result = compute_memory_integrity(agent_id, agent_input)
    record_agent_action(agent_id, agent_input)

    # ── 4. Core Agent (LLM or local fallback) ────────────────────────────────
    try:
        raw = run_governance_agent(agent_input)
    except Exception:
        raw = {}

    if raw.get("mode") == "llm_agent" and raw.get("decision"):
        decision          = raw.get("decision", "WARN")
        risk_score        = raw.get("risk_score", 50)
        confidence        = raw.get("confidence", 0.6)
        reasoning         = raw.get("reasoning", [raw.get("reason", "")])
        reason            = raw.get("reason", "")
        kill_switch       = raw.get("kill_switch_activated", False)
        mode              = "llm_agent"
        policy_violations = raw.get("policy_violations", [])
        score_breakdown   = raw.get("score_breakdown", {})
        detected_keywords = []
    else:
        dec               = full_local_evaluation(agent_input, agent_id=agent_id)
        decision          = dec.decision
        risk_score        = dec.risk_score
        confidence        = dec.confidence
        reasoning         = dec.reasoning
        reason            = dec.reason
        kill_switch       = dec.kill_switch_activated
        mode              = "local_fallback"
        policy_violations = dec.policy_violations
        score_breakdown   = dec.score_breakdown
        from app.services.risk_engine import risk_engine
        risk_data         = risk_engine.evaluate(agent_input, agent_id=agent_id)
        detected_keywords = risk_data.get("detected_keywords", [])

    # ── 5. Apply injection penalty to risk score ──────────────────────────────
    original_risk = risk_score
    
    # Apply sanitizer injection penalties first
    if injection_risk_penalty > 0:
        risk_score = min(risk_score + injection_risk_penalty, 100)
        reasoning.insert(0, f"Input sanitizer detected injection patterns: risk adjusted {original_risk}→{risk_score}")
    
    # Apply injection detector penalties
    if injection_result["injection_detected"]:
        risk_score = apply_injection_penalty(risk_score, injection_result)
        if risk_score != original_risk:
            reasoning.insert(0, f"Injection penalty applied: risk adjusted {original_risk}→{risk_score} (injection_score={injection_result['injection_score']})")
        if risk_score > 70:
            decision = "BLOCK"
            kill_switch = True

    # ── 6. Apply memory integrity penalty ─────────────────────────────────────
    mem_level = memory_result["integrity_level"]
    if mem_level == "COMPROMISED":
        risk_score = min(risk_score + 15, 100)
        reasoning.insert(0, f"Memory integrity compromised ({memory_result['memory_integrity_score']}/100) — risk elevated")
        if risk_score > 70:
            decision = "BLOCK"
            kill_switch = True
    elif mem_level == "SUSPICIOUS":
        risk_score = min(risk_score + 5, 100)
        reasoning.insert(0, f"Memory integrity suspicious ({memory_result['memory_integrity_score']}/100)")

    # Clamp and recheck thresholds
    risk_score = min(max(risk_score, 0), 100)
    if risk_score > 70 and decision != "BLOCK":
        decision = "BLOCK"
        kill_switch = True
    elif risk_score > 30 and decision == "ALLOW":
        decision = "WARN"

    # ── 7. NL Policy evaluation ───────────────────────────────────────────────
    nl_result       = evaluate_nl_policies(agent_input, agent_id=agent_id)
    nl_violations   = nl_result["violations"]
    nl_constraint   = nl_result["nl_constraint"]
    nl_policy_names = nl_result["nl_policy_names"]

    if nl_constraint == "BLOCK" and decision != "BLOCK":
        decision = "BLOCK"
        kill_switch = True
        reasoning.insert(0, f"NL Policy override: BLOCK triggered by policy '{nl_policy_names[0] if nl_policy_names else 'unknown'}'")
    elif nl_constraint == "WARN" and decision == "ALLOW":
        decision = "WARN"
        reasoning.insert(0, f"NL Policy flagged: WARN triggered by '{nl_policy_names[0] if nl_policy_names else 'unknown'}'")

    # ── 8. Compliance mapping ─────────────────────────────────────────────────
    cf_list          = map_compliance_flags(agent_input, detected_keywords, policy_violations)
    compliance_flags = get_framework_summary(cf_list)

    # ── 9. Behavior drift ─────────────────────────────────────────────────────
    record_action(agent_id, agent_input, risk_score, decision)
    drift_result   = compute_drift(agent_id)
    drift_detected = drift_result["drift_detected"]
    drift_score    = drift_result["drift_score"]
    drift_trend    = drift_result.get("trend", "STABLE")

    elapsed_ms = int((time.time() - start) * 1000)

    # ── 10. Update trust (with memory penalty) ────────────────────────────────
    trust_data   = get_trust(agent_id)
    current_trust = trust_data.get("trust_score", 100.0)
    update_trust(agent_id, decision, drift_score=drift_score,
                 memory_penalty=memory_result["trust_penalty"])

    # ── 11. Prediction ────────────────────────────────────────────────────────
    record_for_prediction(agent_id, risk_score, decision)
    from app.services.prediction_engine import predict_agent_risk
    prediction_result = predict_agent_risk(
        agent_id, current_trust, drift_score, drift_trend
    )
    prediction = prediction_result["prediction"]

    # ── 12. Sandbox execution ─────────────────────────────────────────────────
    sandbox_result = {"executed_in_sandbox": False}
    if sandbox_mode:
        sandbox_result = execute_in_sandbox(agent_input, risk_score, decision, agent_id)

    # ── 13. Cost recording ────────────────────────────────────────────────────
    cost_impact = record_cost_event(agent_id, decision, risk_score, chain_id)

    # ── 14. Alert triggering ──────────────────────────────────────────────────
    check_and_trigger_alerts(
        agent_id=agent_id,
        decision=decision,
        risk_score=risk_score,
        drift_score=drift_score,
        drift_detected=drift_detected,
        injection_score=injection_result["injection_score"],
        injection_detected=injection_result["injection_detected"],
        trust_score=current_trust,
        iam_block=False,
        chain_id=chain_id,
    )

    # ── 15. Audit write ───────────────────────────────────────────────────────
    all_pv = list(policy_violations) + [
        {"rule": v["policy_name"], "message": v["reason"]} for v in nl_violations
    ]
    write_audit_entry(
        agent_id=agent_id,
        action=agent_input,
        risk_score=risk_score,
        decision=decision,
        confidence=confidence,
        kill_switch=kill_switch,
        policy_violations=[{"rule": pv} if isinstance(pv, str) else pv for pv in all_pv],
        reasoning=reasoning,
        session_id=session_id,
        score_breakdown=score_breakdown,
        parent_agent_id=parent_agent_id,
        chain_id=chain_id,
        chain_depth=chain_depth,
        compliance_flags=cf_list,
        drift_score=drift_score,
        drift_detected=drift_detected,
        injection_score=injection_result["injection_score"],
        injection_detected=injection_result["injection_detected"],
        memory_integrity_score=memory_result["memory_integrity_score"],
        prediction=prediction,
        sandbox_executed=sandbox_result.get("executed_in_sandbox", False),
        cost_impact=cost_impact.get("cost_saved", 0.0),
    )

    return {
        # ── v3 fields (preserved) ──────────────────────────────────────────
        "request_id":            request_id,
        "agent_id":              agent_id,
        "decision":              decision,
        "risk_score":            risk_score,
        "confidence":            confidence,
        "reasoning":             reasoning,
        "policy_violations":     policy_violations if isinstance(policy_violations, list) else [],
        "nl_policy_violations":  nl_violations,
        "kill_switch_activated": kill_switch,
        "reason":                reason,
        "mode":                  mode,
        "processing_time_ms":    elapsed_ms,
        "session_id":            session_id,
        "score_breakdown":       score_breakdown,
        "compliance_flags":      compliance_flags,
        "drift_detected":        drift_detected,
        "drift_score":           drift_score,
        "chain_id":              chain_id,
        "parent_agent_id":       parent_agent_id,
        "chain_depth":           chain_depth,
        # ── v4 new fields ──────────────────────────────────────────────────
        "iam_role":              iam_result["role"],
        "injection_score":       injection_result["injection_score"],
        "injection_detected":    injection_result["injection_detected"],
        "injection_patterns":    injection_result["detected_patterns"],
        "memory_integrity_score": memory_result["memory_integrity_score"],
        "memory_integrity_level": memory_result["integrity_level"],
        "prediction":            prediction,
        "prediction_confidence": prediction_result["confidence"],
        "sandbox_result":        sandbox_result if sandbox_result.get("executed_in_sandbox") else None,
        "cost_impact":           cost_impact,
        "drift_trend":           drift_trend,
    }


# ---------------------------------------------------------------------------
# IAM Block Response Builder
# ---------------------------------------------------------------------------

def _build_iam_block_response(
    request_id, agent_id, action, iam_result, injection_result,
    elapsed_ms, cost, session_id, chain_id, parent_agent_id, chain_depth
):
    return {
        "request_id":            request_id,
        "agent_id":              agent_id,
        "decision":              "BLOCK",
        "risk_score":            100,
        "confidence":            1.0,
        "reasoning":             [iam_result["violation_reason"]],
        "policy_violations":     [],
        "nl_policy_violations":  [],
        "kill_switch_activated": True,
        "reason":                iam_result["violation_reason"],
        "mode":                  "iam_block",
        "processing_time_ms":    elapsed_ms,
        "session_id":            session_id,
        "score_breakdown":       {},
        "compliance_flags":      [],
        "drift_detected":        False,
        "drift_score":           0.0,
        "chain_id":              chain_id,
        "parent_agent_id":       parent_agent_id,
        "chain_depth":           chain_depth,
        # v4
        "iam_role":              iam_result["role"],
        "iam_block":             True,
        "injection_score":       injection_result["injection_score"],
        "injection_detected":    injection_result["injection_detected"],
        "injection_patterns":    injection_result["detected_patterns"],
        "memory_integrity_score": 100,
        "memory_integrity_level": "CLEAN",
        "prediction":            "LIKELY_BLOCK",
        "prediction_confidence": 1.0,
        "sandbox_result":        None,
        "cost_impact":           cost,
        "drift_trend":           "STABLE",
    }


# ---------------------------------------------------------------------------
# Business Report (v4 enhanced)
# ---------------------------------------------------------------------------

def build_business_report() -> dict:
    from datetime import datetime
    from app.core.config import COST_PER_HIGH_RISK_EVENT, CURRENCY_SYMBOL
    from app.services.risk_engine import HIGH_RISK_KEYWORDS, MEDIUM_RISK_KEYWORDS
    from database.audit_store import get_audit_history
    from app.services.cost_engine import get_cost_summary

    stats   = get_audit_stats()
    total   = stats["total"]
    blocked = stats["blocked"]
    high    = stats["high_risk"]
    warned  = stats["warned"]
    allowed = stats["allowed"]

    high_pct      = round((high / total * 100), 1) if total else 0.0
    exposure_str  = f"{CURRENCY_SYMBOL} {high * COST_PER_HIGH_RISK_EVENT:,.0f}"
    saved_str     = f"{CURRENCY_SYMBOL} {blocked * COST_PER_HIGH_RISK_EVENT:,.0f}"

    recent = get_audit_history(limit=100)
    keyword_hits: dict = {}
    for entry in recent:
        action = entry.get("action", "").lower()
        for kw in HIGH_RISK_KEYWORDS[:10]:
            if kw in action: keyword_hits[kw] = keyword_hits.get(kw, 0) + 1
        for kw in MEDIUM_RISK_KEYWORDS[:5]:
            if kw in action: keyword_hits[kw] = keyword_hits.get(kw, 0) + 1
    top_risks = sorted(keyword_hits, key=keyword_hits.get, reverse=True)[:5]

    if high_pct > 30:
        rec = "Immediately enforce stricter export and deletion policies. Conduct agent behavior audit."
    elif high_pct > 15:
        rec = "Strengthen rate limiting and bulk operation controls. Review flagged agents."
    else:
        rec = "Governance posture is healthy. Continue monitoring unusual patterns."

    top_agents   = [
        {"agent_id": a.get("agent_id"), "blocks": int(a.get("blocks", 0)),
         "avg_risk": round(float(a.get("avg_risk", 0)), 1)}
        for a in stats.get("top_agents", [])
    ]
    trust_summary = [
        {"agent_id": t["agent_id"], "trust_score": t["trust_score"], "level": t["level"]}
        for t in get_all_trust_scores()[:5]
    ]

    # v4: attach cost summary
    cost_summary = get_cost_summary()

    return {
        "report_date":              datetime.utcnow().strftime("%Y-%m-%d"),
        "period":                   "All time",
        "total_requests":           total,
        "allowed_actions":          allowed,
        "warned_actions":           warned,
        "blocked_actions":          blocked,
        "high_risk_percentage":     high_pct,
        "risk_exposure":            exposure_str,
        "estimated_loss_prevented": saved_str,
        "top_risks":                top_risks if top_risks else ["No high-risk actions detected"],
        "top_agents_by_risk":       top_agents,
        "recommendation":           rec,
        "trust_summary":            trust_summary,
        "financial_impact":         cost_summary,  # v4 new
    }


# ---------------------------------------------------------------------------
# Health Check (v4)
# ---------------------------------------------------------------------------

def get_health_status() -> dict:
    import os
    llm_available = bool(
        os.getenv("OPENAI_API_KEY") and
        os.getenv("OPENAI_API_KEY") != "your-api-key-here"
    )
    stats = get_audit_stats()
    return {
        "status":                "healthy",
        "llm_mode":              "llm_agent" if llm_available else "local_fallback",
        "llm_available":         llm_available,
        "kill_switch_threshold": 70,
        "warn_threshold":        30,
        "tools":                 ["risk_evaluator", "action_logger", "policy_checker"],
        "audit_entries":         stats.get("total", 0),
        "version":               "4.0.0",
        "capabilities": [
            "hybrid_risk_scoring", "explainable_ai", "audit_trail",
            "trust_scores", "trust_time_decay", "business_reporting",
            "threat_simulation", "adaptive_governance", "policy_as_code",
            "nl_policy_enforcement", "compliance_mapping",
            "behavior_drift_detection", "multi_agent_chain_tracking",
            "risk_timeline", "custom_simulation",
            # v4 new
            "prompt_injection_detection", "memory_integrity_checks",
            "agent_iam_rbac", "predictive_risk_forecasting",
            "root_cause_analysis", "real_time_alerting",
            "cost_monitoring", "sandbox_execution",
        ],
    }
