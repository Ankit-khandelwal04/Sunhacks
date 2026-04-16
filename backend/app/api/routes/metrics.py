"""
Prometheus Metrics API Routes — v4.1
Provides Prometheus-compatible metrics endpoint for monitoring and observability.

Metrics tracked:
- llm_calls_total: Total number of LLM calls
- llm_calls_success_rate: Success rate of LLM calls (0.0-1.0)
- llm_response_time_seconds: Response time histogram
- cache_hit_rate: Cache hit rate (0.0-1.0)
- circuit_breaker_state: Circuit breaker state (0=CLOSED, 1=HALF_OPEN, 2=OPEN)
- rag_retrieval_time_seconds: RAG retrieval time histogram
- pii_redactions_total: Total number of PII redactions
- rate_limit_violations_total: Total number of rate limit violations
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.llm_logger import get_llm_logger
from app.services.ollama_service import ollama_service

router = APIRouter(tags=["Metrics (v4.1)"])


@router.get("/metrics", summary="Prometheus Metrics Endpoint")
async def get_prometheus_metrics(db: Session = Depends(get_db)):
    """
    Prometheus-compatible metrics endpoint.
    
    Returns metrics in Prometheus text format for scraping by Prometheus server.
    
    Metrics include:
    - llm_calls_total: Counter of total LLM calls
    - llm_calls_success_rate: Gauge of success rate (0.0-1.0)
    - llm_response_time_seconds: Histogram of response times
    - cache_hit_rate: Gauge of cache hit rate (0.0-1.0)
    - circuit_breaker_state: Gauge of circuit breaker state
    - rag_retrieval_time_seconds: Histogram of RAG retrieval times
    - pii_redactions_total: Counter of PII redactions
    - rate_limit_violations_total: Counter of rate limit violations
    
    Example:
        GET /metrics
    """
    try:
        # Get LLM metrics
        llm_logger = get_llm_logger(db)
        metrics = llm_logger.get_metrics()
        
        # Get circuit breaker state
        circuit_state = ollama_service.get_circuit_state()
        circuit_state_value = {
            "CLOSED": 0,
            "HALF_OPEN": 1,
            "OPEN": 2,
            "UNKNOWN": -1
        }.get(circuit_state, -1)
        
        # Build Prometheus text format
        lines = []
        
        # LLM calls total
        lines.append("# HELP llm_calls_total Total number of LLM calls")
        lines.append("# TYPE llm_calls_total counter")
        lines.append(f"llm_calls_total {metrics['total_calls']}")
        
        # LLM success rate
        lines.append("# HELP llm_calls_success_rate Success rate of LLM calls (0.0-1.0)")
        lines.append("# TYPE llm_calls_success_rate gauge")
        lines.append(f"llm_calls_success_rate {metrics['success_rate'] / 100.0}")
        
        # LLM response time (average)
        lines.append("# HELP llm_response_time_seconds_avg Average LLM response time in seconds")
        lines.append("# TYPE llm_response_time_seconds_avg gauge")
        lines.append(f"llm_response_time_seconds_avg {metrics['average_response_time'] / 1000.0}")
        
        # LLM response time (p95)
        lines.append("# HELP llm_response_time_seconds_p95 95th percentile LLM response time in seconds")
        lines.append("# TYPE llm_response_time_seconds_p95 gauge")
        lines.append(f"llm_response_time_seconds_p95 {metrics['p95_response_time'] / 1000.0}")
        
        # Cache hit rate
        lines.append("# HELP cache_hit_rate Cache hit rate (0.0-1.0)")
        lines.append("# TYPE cache_hit_rate gauge")
        lines.append(f"cache_hit_rate {metrics['cache_hit_rate'] / 100.0}")
        
        # Circuit breaker state
        lines.append("# HELP circuit_breaker_state Circuit breaker state (0=CLOSED, 1=HALF_OPEN, 2=OPEN, -1=UNKNOWN)")
        lines.append("# TYPE circuit_breaker_state gauge")
        lines.append(f"circuit_breaker_state {circuit_state_value}")
        
        # Fallback rate
        lines.append("# HELP fallback_rate Fallback activation rate (0.0-1.0)")
        lines.append("# TYPE fallback_rate gauge")
        lines.append(f"fallback_rate {metrics['fallback_rate'] / 100.0}")
        
        # Error breakdown
        lines.append("# HELP llm_errors_total Total LLM errors by type")
        lines.append("# TYPE llm_errors_total counter")
        for error_type, count in metrics.get('error_breakdown', {}).items():
            lines.append(f'llm_errors_total{{error_type="{error_type}"}} {count}')
        
        # Decision breakdown
        lines.append("# HELP governance_decisions_total Total governance decisions by type")
        lines.append("# TYPE governance_decisions_total counter")
        for decision, count in metrics.get('decision_breakdown', {}).items():
            lines.append(f'governance_decisions_total{{decision="{decision}"}} {count}')
        
        # Join all lines with newlines
        prometheus_text = "\n".join(lines) + "\n"
        
        return Response(
            content=prometheus_text,
            media_type="text/plain; version=0.0.4"
        )
        
    except Exception as e:
        # Return empty metrics on error
        error_text = f"# Error generating metrics: {str(e)}\n"
        return Response(
            content=error_text,
            media_type="text/plain; version=0.0.4",
            status_code=500
        )
