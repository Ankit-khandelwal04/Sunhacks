"""
System Status Service — v4.0
Provides real-time system health monitoring and live metrics.

Features:
- Service health checks (API, Risk Engine, Database, Ollama)
- Live metrics calculation (evaluations, blocks, money saved)
- System status aggregation
"""

import requests
from typing import Dict
from datetime import datetime

from database.audit_store import get_audit_stats, _DB_AVAILABLE
from app.services.risk_engine import risk_engine
from app.services.ollama_service import ollama_service
from app.core.config import COST_PER_HIGH_RISK_EVENT


# ---------------------------------------------------------------------------
# Service Health Checks
# ---------------------------------------------------------------------------

def check_api_service() -> bool:
    """API service is healthy if this function runs."""
    return True


def check_risk_engine() -> bool:
    """Check if risk engine can evaluate actions."""
    try:
        result = risk_engine.evaluate("test health check", agent_id="system_health")
        return result is not None and "risk_score" in result
    except Exception:
        return False


def check_database() -> bool:
    """Check if database is accessible."""
    if not _DB_AVAILABLE:
        return False
    try:
        from database.audit_store import _get_connection
        conn = _get_connection()
        try:
            conn.execute("SELECT 1").fetchone()
            return True
        finally:
            conn.close()
    except Exception:
        return False


def check_ollama_service() -> bool:
    """Check if Ollama service is available."""
    try:
        return ollama_service.is_available()
    except Exception:
        return False


def check_agent_pipeline() -> bool:
    """Check if agent pipeline is operational."""
    try:
        # Agent pipeline is operational if we can import the main agent
        from app.agents.main_agent import run_governance_agent
        return True
    except Exception:
        return False


def check_services() -> Dict[str, bool]:
    """
    Run all service health checks.
    
    Returns:
        Dict with service names and their health status
    """
    return {
        "api": check_api_service(),
        "risk_engine": check_risk_engine(),
        "agent_pipeline": check_agent_pipeline(),
        "database": check_database(),
        "ollama": check_ollama_service(),
    }


# ---------------------------------------------------------------------------
# Metrics Calculation
# ---------------------------------------------------------------------------

def calculate_metrics() -> Dict[str, int]:
    """
    Calculate live system metrics from audit database.
    
    Returns:
        Dict with:
        - total_evaluations: total rows in audit_log
        - blocks_prevented: count where decision == "BLOCK"
        - money_saved_inr: blocks_prevented * COST_PER_HIGH_RISK_EVENT
    """
    try:
        stats = get_audit_stats()
        
        total_evaluations = stats.get("total", 0)
        blocks_prevented = stats.get("blocked", 0)
        money_saved_inr = blocks_prevented * COST_PER_HIGH_RISK_EVENT
        
        return {
            "total_evaluations": total_evaluations,
            "blocks_prevented": blocks_prevented,
            "money_saved_inr": money_saved_inr,
        }
    except Exception:
        # Return zeros if database is unavailable
        return {
            "total_evaluations": 0,
            "blocks_prevented": 0,
            "money_saved_inr": 0,
        }


# ---------------------------------------------------------------------------
# System Status Aggregation
# ---------------------------------------------------------------------------

def get_system_status() -> Dict:
    """
    Get complete system status including service health and metrics.
    
    Returns:
        Dict with:
        - status: "healthy" | "degraded" | "down"
        - services: Dict of service health checks
        - metrics: Dict of live metrics
        - timestamp: ISO timestamp
        - uptime_info: Additional system info
    """
    services = check_services()
    metrics = calculate_metrics()
    
    # Determine overall system status
    all_healthy = all(services.values())
    critical_services = ["api", "risk_engine", "database"]
    critical_healthy = all(services.get(s, False) for s in critical_services)
    
    if all_healthy:
        status = "healthy"
    elif critical_healthy:
        status = "degraded"  # Non-critical services down
    else:
        status = "down"  # Critical services down
    
    return {
        "status": status,
        "services": services,
        "metrics": metrics,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "uptime_info": {
            "all_services_count": len(services),
            "healthy_services_count": sum(1 for v in services.values() if v),
            "critical_services_healthy": critical_healthy,
        }
    }
