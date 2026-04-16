"""
System Status API Routes — v4.0
Real-time system health monitoring and live metrics.

Endpoints:
    GET  /api/v1/system/status  — Complete system status with metrics
"""

from fastapi import APIRouter

from app.services.system_service import get_system_status
from app.utils.response import success_response, error_response

router = APIRouter(prefix="/api/v1/system", tags=["System Status"])


@router.get(
    "/status",
    summary="Get System Status",
    description=(
        "Returns real-time system health status including:\n"
        "- Service health checks (API, Risk Engine, Database, Ollama, Agent Pipeline)\n"
        "- Live metrics (total evaluations, blocks prevented, money saved)\n"
        "- Overall system status (healthy/degraded/down)\n\n"
        "This endpoint is designed for dashboard monitoring and should be polled every 10-15 seconds."
    )
)
async def system_status():
    """
    Get complete system status.
    
    Returns:
        {
            "status": "healthy" | "degraded" | "down",
            "services": {
                "api": true,
                "risk_engine": true,
                "agent_pipeline": true,
                "database": true,
                "ollama": true
            },
            "metrics": {
                "total_evaluations": 0,
                "blocks_prevented": 0,
                "money_saved_inr": 0
            },
            "timestamp": "2026-04-11T...",
            "uptime_info": {
                "all_services_count": 5,
                "healthy_services_count": 5,
                "critical_services_healthy": true
            }
        }
    """
    try:
        status_data = get_system_status()
        return success_response(data=status_data)
    except Exception as e:
        return error_response(
            f"Failed to retrieve system status: {str(e)}", 
            status_code=500
        )
