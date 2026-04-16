"""
LLM Observability API Routes — v4.1
Comprehensive LLM interaction logging, metrics, and circuit breaker management.

New endpoints:
    GET  /api/v1/llm/logs           — Query LLM interaction logs with filtering
    GET  /api/v1/llm/metrics        — Aggregated LLM statistics and performance metrics
    GET  /api/v1/llm/models         — List available Ollama models
    POST /api/v1/llm/circuit/reset  — Manually reset circuit breaker (admin operation)
"""

import os
import requests
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.llm_logger import get_llm_logger
from app.services.ollama_service import ollama_service
from app.utils.response import success_response, error_response
from database.audit_store import write_audit_entry

router = APIRouter(prefix="/api/v1/llm", tags=["LLM Observability (v4.1)"])


# ─── Request/Response Models ──────────────────────────────────────────────────

class CircuitResetRequest(BaseModel):
    """Request model for circuit breaker reset."""
    reason: str


# ─── LLM Logs Query ───────────────────────────────────────────────────────────

@router.get("/logs", summary="Query LLM Interaction Logs")
async def get_llm_logs(
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    start_time: Optional[str] = Query(None, description="Filter by start timestamp (ISO 8601)"),
    end_time: Optional[str] = Query(None, description="Filter by end timestamp (ISO 8601)"),
    success: Optional[bool] = Query(None, description="Filter by success status"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    db: Session = Depends(get_db),
):
    """
    Query LLM interaction logs with filtering and pagination.
    
    Returns detailed logs of all LLM calls including:
    - Prompt and response text
    - Response time and token usage
    - Success/failure status with error details
    - Circuit breaker state and cache hit status
    - Governance decision and risk score
    - Session and chain IDs for correlation
    
    Supports filtering by:
    - agent_id: Filter logs for specific agent
    - start_time/end_time: Time range filter (ISO 8601 format)
    - success: Filter by success/failure status
    
    Pagination:
    - limit: Max results per page (1-1000, default: 100)
    - offset: Number of results to skip (default: 0)
    
    Example:
        GET /api/v1/llm/logs?agent_id=governance_agent&success=false&limit=50
    """
    try:
        # Parse timestamps if provided
        start_dt = None
        end_dt = None
        
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            except ValueError:
                return error_response(
                    f"Invalid start_time format: {start_time}. Use ISO 8601 format.",
                    status_code=400
                )
        
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            except ValueError:
                return error_response(
                    f"Invalid end_time format: {end_time}. Use ISO 8601 format.",
                    status_code=400
                )
        
        # Get LLM logger instance
        llm_logger = get_llm_logger(db)
        
        # Query logs with filters
        logs = llm_logger.get_logs(
            agent_id=agent_id,
            start_time=start_dt,
            end_time=end_dt,
            success=success,
            limit=limit,
            offset=offset,
        )
        
        return success_response(data={
            "total": len(logs),
            "limit": limit,
            "offset": offset,
            "logs": logs,
        })
        
    except Exception as e:
        return error_response(
            f"Failed to query LLM logs: {str(e)}",
            status_code=500
        )


# ─── LLM Metrics ──────────────────────────────────────────────────────────────

@router.get("/metrics", summary="Aggregated LLM Statistics")
async def get_llm_metrics(
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    start_time: Optional[str] = Query(None, description="Filter by start timestamp (ISO 8601)"),
    end_time: Optional[str] = Query(None, description="Filter by end timestamp (ISO 8601)"),
    db: Session = Depends(get_db),
):
    """
    Get aggregated LLM performance metrics and statistics.
    
    Returns comprehensive metrics including:
    - total_calls: Total number of LLM calls
    - success_rate: Percentage of successful calls
    - average_response_time: Mean response time in milliseconds
    - p95_response_time: 95th percentile response time
    - cache_hit_rate: Percentage of cache hits
    - fallback_rate: Percentage of fallback activations
    - circuit_breaker_state: Current circuit breaker state
    - error_breakdown: Count by error type
    - decision_breakdown: Count by governance decision
    
    Supports filtering by:
    - agent_id: Metrics for specific agent
    - start_time/end_time: Time range filter (ISO 8601 format)
    
    Example:
        GET /api/v1/llm/metrics?agent_id=governance_agent&start_time=2024-01-15T00:00:00Z
    """
    try:
        # Parse timestamps if provided
        start_dt = None
        end_dt = None
        
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            except ValueError:
                return error_response(
                    f"Invalid start_time format: {start_time}. Use ISO 8601 format.",
                    status_code=400
                )
        
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            except ValueError:
                return error_response(
                    f"Invalid end_time format: {end_time}. Use ISO 8601 format.",
                    status_code=400
                )
        
        # Get LLM logger instance
        llm_logger = get_llm_logger(db)
        
        # Compute metrics
        metrics = llm_logger.get_metrics(
            agent_id=agent_id,
            start_time=start_dt,
            end_time=end_dt,
        )
        
        return success_response(data=metrics)
        
    except Exception as e:
        return error_response(
            f"Failed to compute LLM metrics: {str(e)}",
            status_code=500
        )


# ─── Available Ollama Models ──────────────────────────────────────────────────

@router.get("/models", summary="List Available Ollama Models")
async def get_ollama_models():
    """
    List all available Ollama models on the local server.
    
    Returns information about:
    - Available models with size and quantization details
    - Current model in use for LLM calls
    - Current embedding model for RAG
    
    Example response:
    {
      "models": [
        {
          "name": "phi3:mini",
          "size": "2.2 GB",
          "quantization": "Q4_0",
          "status": "available",
          "family": "phi",
          "parameter_count": "3.8B"
        }
      ],
      "current_model": "phi3:mini",
      "embedding_model": "nomic-embed-text"
    }
    """
    try:
        # Get Ollama base URL from environment
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        
        # Query Ollama API for available models
        response = requests.get(
            f"{base_url}/api/tags",
            timeout=5,
        )
        response.raise_for_status()
        
        models_data = response.json()
        
        # Format model information
        models = []
        for m in models_data.get("models", []):
            model_info = {
                "name": m.get("name", "unknown"),
                "size": m.get("size", "unknown"),
                "quantization": m.get("details", {}).get("quantization_level", "unknown"),
                "status": "available",
                "family": m.get("details", {}).get("family", "unknown"),
                "parameter_count": m.get("details", {}).get("parameter_size", "unknown"),
            }
            models.append(model_info)
        
        return success_response(data={
            "models": models,
            "current_model": os.getenv("OLLAMA_MODEL", "phi3:mini"),
            "embedding_model": os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
        })
        
    except requests.exceptions.RequestException as e:
        return error_response(
            f"Failed to connect to Ollama server: {str(e)}",
            status_code=503
        )
    except Exception as e:
        return error_response(
            f"Failed to fetch models: {str(e)}",
            status_code=500
        )


# ─── Circuit Breaker Reset ────────────────────────────────────────────────────

@router.post("/circuit/reset", summary="Manually Reset Circuit Breaker")
async def reset_circuit_breaker(
    request: CircuitResetRequest,
):
    """
    Manually reset the circuit breaker to CLOSED state (admin operation).
    
    This endpoint should be used by administrators when they've verified
    that Ollama is healthy and want to force the circuit breaker closed.
    
    The reset operation:
    1. Records the previous circuit breaker state
    2. Resets the circuit breaker to CLOSED
    3. Clears failure count
    4. Logs the reset to the audit trail
    
    Request body:
    {
      "reason": "Verified Ollama is healthy after maintenance"
    }
    
    Example response:
    {
      "message": "Circuit breaker reset successfully",
      "previous_state": "OPEN",
      "current_state": "CLOSED",
      "reset_by": "admin",
      "reset_at": "2024-01-15T10:30:45Z"
    }
    """
    try:
        # Get previous state
        previous_state = ollama_service.get_circuit_state()
        
        # Reset circuit breaker
        ollama_service.reset_circuit()
        
        # Get new state
        current_state = ollama_service.get_circuit_state()
        
        # Log to audit trail
        write_audit_entry(
            agent_id="system",
            action="circuit_breaker_reset",
            risk_score=0,
            decision="ALLOW",
            confidence=1.0,
            kill_switch=False,
            policy_violations=[],
            reasoning=[f"Manual circuit breaker reset: {request.reason}"],
        )
        
        return success_response(data={
            "message": "Circuit breaker reset successfully",
            "previous_state": previous_state,
            "current_state": current_state,
            "reset_by": "admin",
            "reset_at": datetime.utcnow().isoformat() + "Z",
        })
        
    except Exception as e:
        return error_response(
            f"Failed to reset circuit breaker: {str(e)}",
            status_code=500
        )
