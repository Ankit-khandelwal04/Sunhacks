"""
AI Governance & Observability Platform v4.0 — FastAPI Application Entry Point.

v4 adds:
- Agent IAM / RBAC router          (GET/POST /api/v1/iam/*)
- Analytics router                  (GET /api/v1/analytics/*, /api/v1/predict/*, /api/v1/cost/*)
- Alerts router (v4 enhanced)       (GET/POST /api/v1/alerts/*)
- All v3 routers preserved

v3 had:
- Policy-as-Code router             (POST/GET /api/v1/policies/nl)
- Risk Timeline router              (GET /api/v1/agents/{agent_id}/timeline)
- Chain Tracking router             (GET /api/v1/agents/chain/{chain_id})
"""

import os
import uuid
from datetime import datetime
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ── v2 routers (all preserved) ───────────────────────────────────────────────
from app.api.routes.agent   import router as agent_router
from app.api.routes.audit   import router as audit_router
from app.api.routes.report  import router as report_router

# ── v3 routers (all preserved) ───────────────────────────────────────────────
from app.api.routes.policies import router as policies_router
from app.api.routes.timeline import router as timeline_router
from app.api.routes.chain    import router as chain_router

# ── v4 new routers ────────────────────────────────────────────────────────────
from app.api.routes.analytics import router as analytics_router
from app.api.routes.iam       import router as iam_router
from app.api.routes.alerts    import router as alerts_router
from app.api.routes.system    import router as system_router

# ── v4.1 new routers ──────────────────────────────────────────────────────────
from app.api.routes.llm       import router as llm_router
from app.api.routes.metrics   import router as metrics_router

from app.services.risk_engine import risk_engine
from app.agents.tools import _local_policy_check
from app.utils.response import success_response
from database.audit_store import _init_db
from app.services.policy_parser import init_policy_table

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Governance & Observability Platform",
    description=(
        "v4.1 — Autonomous AI Safety & Governance Platform. "
        "Proactive (risk prediction), Preventive (injection detection + IAM), "
        "Explainable (XAI + RCA), Secure (RBAC, memory integrity), "
        "Business-aware (cost monitoring, INR/USD impact tracking). "
        "v4.1 adds: LLM Observability, RAG Policy Intelligence, "
        "PII Redaction, Rate Limiting, Advanced JSON Parsing, Complete Offline Operation."
    ),
    version="4.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register Routers
# ---------------------------------------------------------------------------

# v2 (preserved)
app.include_router(agent_router)
app.include_router(audit_router)
app.include_router(report_router)

# v3 (preserved)
app.include_router(policies_router)
app.include_router(timeline_router)
app.include_router(chain_router)

# v4 (new)
app.include_router(analytics_router)
app.include_router(iam_router)
app.include_router(alerts_router)
app.include_router(system_router)

# v4.1 (new)
app.include_router(llm_router)
app.include_router(metrics_router)

# ---------------------------------------------------------------------------
# In-memory log store
# ---------------------------------------------------------------------------

_log_store: list = []


# ---------------------------------------------------------------------------
# Internal API: Risk Evaluator (hybrid engine)
# ---------------------------------------------------------------------------

class RiskRequest(BaseModel):
    action: str
    agent_id: Optional[str] = "governance_agent"


@app.post("/api/v1/risk/evaluate", tags=["Internal APIs"], summary="Risk Evaluation Service (Hybrid Engine)")
async def evaluate_risk(request: RiskRequest):
    result = risk_engine.evaluate(request.action, agent_id=request.agent_id or "api_caller")
    # v4: also run injection detection
    from app.services.injection_detector import detect_injection
    injection = detect_injection(request.action)
    return success_response(data={
        "risk_score":         result["risk_score"],
        "level":              result["level"],
        "reason":             result["reason"],
        "score_breakdown":    result["score_breakdown"],
        "detected_keywords":  result["detected_keywords"],
        "detected_verb":      result["detected_verb"],
        "policy_violations":  result["policy_violations"],
        "agent_id":           request.agent_id,
        "evaluated_at":       datetime.utcnow().isoformat() + "Z",
        # v4 additions
        "injection_score":    injection["injection_score"],
        "injection_detected": injection["injection_detected"],
        "injection_patterns": injection["detected_patterns"],
    })


# ---------------------------------------------------------------------------
# Internal API: Logger
# ---------------------------------------------------------------------------

class LogRequest(BaseModel):
    entry: str
    source: Optional[str] = "governance_agent"
    severity: Optional[str] = "INFO"


@app.post("/api/v1/logs", tags=["Internal APIs"], summary="Governance Log Service")
async def store_log(request: LogRequest):
    log_id = str(uuid.uuid4())[:8]
    timestamp = datetime.utcnow().isoformat() + "Z"
    _log_store.append({"log_id": log_id, "entry": request.entry,
                        "source": request.source, "severity": request.severity, "timestamp": timestamp})
    return success_response(data={"status": "success", "log_id": log_id,
                                   "message": f"Log entry [{log_id}] stored successfully.",
                                   "timestamp": timestamp})


@app.get("/api/v1/logs", tags=["Internal APIs"], summary="Retrieve Simple Logs")
async def get_logs(limit: int = 50):
    return success_response(data={"total": len(_log_store), "logs": _log_store[-limit:]})


# ---------------------------------------------------------------------------
# Internal API: Policy Checker (v2 built-in rules — preserved)
# ---------------------------------------------------------------------------

class PolicyRequest(BaseModel):
    action: str
    agent_id: Optional[str] = "governance_agent"


@app.post("/api/v1/policies", tags=["Internal APIs"], summary="Policy Compliance Service (Built-in Rules)")
async def check_policy(request: PolicyRequest):
    result = _local_policy_check(request.action)
    return success_response(data={
        "compliant":      result["compliant"],
        "violated_rules": result["violated_rules"],
        "message":        result["message"],
        "checked_at":     datetime.utcnow().isoformat() + "Z",
    })


# ---------------------------------------------------------------------------
# Root & System health
# ---------------------------------------------------------------------------

@app.get("/", tags=["System"])
async def root():
    return success_response(data={
        "platform": "AI Governance & Observability Platform",
        "version":  "4.1.0",
        "status":   "operational",
        "endpoints": {
            # v2 (preserved)
            "agent_run":        "POST /agent/run",
            "simulation":       "POST /agent/simulate",
            "custom_sim":       "POST /agent/simulate/custom",
            "classic_sim":      "POST /agent/simulate/classic",
            "agent_health":     "GET  /agent/health",
            "trust_score":      "GET  /agent/trust/{agent_id}",
            "audit_history":    "GET  /api/v1/audit/history",
            "audit_stats":      "GET  /api/v1/audit/stats",
            "ceo_report":       "GET  /api/v1/report/summary",
            "risk_report":      "GET  /api/v1/report/risk",
            "risk_api":         "POST /api/v1/risk/evaluate",
            "policy_api":       "POST /api/v1/policies",
            # v3 (preserved)
            "nl_policy_create": "POST /api/v1/policies/nl",
            "nl_policy_list":   "GET  /api/v1/policies/nl",
            "nl_policy_eval":   "POST /api/v1/policies/nl/evaluate",
            "risk_timeline":    "GET  /api/v1/agents/{agent_id}/timeline",
            "chain_graph":      "GET  /api/v1/agents/chain/{chain_id}",
            "chain_list":       "GET  /api/v1/agents/chains",
            "drift_report":     "GET  /agent/drift/{agent_id}",
            # v4 (new)
            "alerts":           "GET  /api/v1/alerts",
            "alerts_webhook":   "POST /api/v1/alerts/webhook",
            "rca":              "GET  /api/v1/analytics/rca",
            "rca_agent":        "GET  /api/v1/analytics/rca/{agent_id}",
            "predictions":      "GET  /api/v1/predict",
            "predict_agent":    "GET  /api/v1/predict/{agent_id}",
            "cost":             "GET  /api/v1/cost",
            "cost_agent":       "GET  /api/v1/cost/{agent_id}",
            "iam_roles":        "GET  /api/v1/iam/roles",
            "iam_assign":       "POST /api/v1/iam/assign",
            "iam_check":        "POST /api/v1/iam/check",
            # v4.1 (new)
            "llm_logs":         "GET  /api/v1/llm/logs",
            "llm_metrics":      "GET  /api/v1/llm/metrics",
            "llm_models":       "GET  /api/v1/llm/models",
            "circuit_reset":    "POST /api/v1/llm/circuit/reset",
            "docs":             "GET  /docs",
        },
    })


@app.get("/health", tags=["System"])
async def system_health():
    """Enhanced health check with Ollama status and circuit breaker state."""
    from app.services.ollama_service import ollama_service
    
    # Check Ollama availability
    ollama_available = ollama_service.is_available()
    circuit_state = ollama_service.get_circuit_state()
    
    # Determine overall status
    status = "healthy"
    if circuit_state == "OPEN":
        status = "degraded"
    
    # Determine LLM mode
    llm_mode = "llm_agent" if ollama_available else "local_fallback"
    
    return success_response(data={
        "status": status,
        "version": "4.1.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "log_entries": len(_log_store),
        "llm_mode": llm_mode,
        "llm_available": ollama_available,
        "ollama_available": ollama_available,
        "ollama_model": os.getenv("OLLAMA_MODEL", "phi3:mini"),
        "circuit_breaker_state": circuit_state,
        "openai_configured": bool(
            os.getenv("OPENAI_API_KEY") and
            os.getenv("OPENAI_API_KEY") != "your-api-key-here"
        ),
    })


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def startup_event():
    _init_db()
    init_policy_table()
    
    # Initialize v4 services with historical data
    try:
        from app.services.data_initializer import initialize_from_audit_history
        init_result = initialize_from_audit_history(limit=500)
        if init_result.get("initialized"):
            print(f"  [✓] Initialized v4 services: {init_result['events_processed']} events processed")
            print(f"      Cost events: {init_result['cost_events']}, Predictions: {init_result['prediction_events']}, Alerts: {init_result['alerts_generated']}")
        else:
            print(f"  [!] v4 services initialization skipped: {init_result.get('reason', 'unknown')}")
    except Exception as e:
        print(f"  [!] v4 services initialization failed: {e}")
    
    print("\n" + "=" * 62)
    print("  [*] AI Governance & Observability Platform v4.1")
    print("=" * 62)
    llm_mode = (
        "LLM Agent"
        if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_API_KEY") != "your-api-key-here"
        else "Local Fallback"
    )
    print(f"  LLM Mode:        {llm_mode}")
    print("  API Docs:        http://localhost:8000/docs")
    print("  Kill Switch:     risk_score > 70")
    print("  v4 features:     Injection Detection, Memory Integrity,")
    print("                   Agent IAM/RBAC, Predictive Forecasting,")
    print("                   Root Cause Analysis, Real-Time Alerts,")
    print("                   Cost Monitoring, Sandbox Execution")
    print("  v4.1 features:   LLM Observability, RAG Policy Retrieval,")
    print("                   PII Redaction, Rate Limiting,")
    print("                   Advanced JSON Parsing, Offline Operation")
    print("=" * 62 + "\n")
