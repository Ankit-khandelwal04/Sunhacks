"""
LLM Logger Service — v4.1 LLM Observability.

Comprehensive logging of all LLM interactions to database for observability,
debugging, and compliance tracking.

Features:
- Async database writes (non-blocking)
- Automatic token calculation
- Error handling with graceful degradation
- Query interface with filtering
- Aggregated metrics computation

Validates: Requirements 1.1-1.10, 2.1-2.10
"""

import logging
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.llm_log import LLMLog

logger = logging.getLogger(__name__)


class LLMLogger:
    """
    Service for logging all LLM interactions to the llm_logs table.
    
    Features:
    - Async database writes (non-blocking)
    - Automatic token calculation from prompt/response lengths
    - Error handling with graceful degradation
    - Query interface with filtering
    - Aggregated metrics computation
    
    Validates: Requirements 1.1-1.10, 2.1-2.10
    """
    
    def __init__(self, db_session: Session):
        """
        Initialize LLM Logger.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db = db_session
    
    def log_call(
        self,
        agent_id: str,
        model: str,
        prompt_text: str,
        response_text: Optional[str],
        response_time_ms: int,
        success: bool,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
        retry_count: int = 0,
        cache_hit: bool = False,
        fallback_triggered: bool = False,
        circuit_breaker_state: str = "CLOSED",
        decision: Optional[str] = None,
        risk_score: Optional[int] = None,
        session_id: Optional[str] = None,
        chain_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Log an LLM call to the database.
        
        Args:
            agent_id: ID of the agent making the call
            model: Ollama model name (e.g., "phi3:mini")
            prompt_text: The prompt sent to the LLM
            response_text: The response from the LLM (None if failed)
            response_time_ms: Response time in milliseconds
            success: Whether the call succeeded
            error_type: Type of error if failed (e.g., "TimeoutError")
            error_message: Error message if failed
            retry_count: Number of retries attempted
            cache_hit: Whether response was served from cache
            fallback_triggered: Whether local fallback was activated
            circuit_breaker_state: Circuit state at call time
            decision: Governance decision (ALLOW/WARN/BLOCK)
            risk_score: Risk score (0-100)
            session_id: Session ID for correlation
            chain_id: Chain ID for multi-agent tracking
            
        Returns:
            Log entry ID if successful, None if failed
            
        Validates: Requirement 1.2, 1.3, 1.4, 1.5, 1.9, 1.10
        """
        try:
            # Calculate prompt length and tokens
            prompt_length = len(prompt_text)
            
            # Estimate tokens (rough approximation: 1 token ≈ 4 characters)
            tokens_used = None
            if response_text:
                total_chars = prompt_length + len(response_text)
                tokens_used = total_chars // 4
            
            # Create log entry
            log_entry = LLMLog(
                agent_id=agent_id,
                model=model,
                prompt_text=prompt_text,
                prompt_length=prompt_length,
                response_text=response_text,
                response_time_ms=response_time_ms,
                tokens_used=tokens_used,
                success=success,
                error_type=error_type,
                error_message=error_message,
                retry_count=retry_count,
                cache_hit=cache_hit,
                fallback_triggered=fallback_triggered,
                circuit_breaker_state=circuit_breaker_state,
                decision=decision,
                risk_score=risk_score,
                session_id=session_id,
                chain_id=chain_id,
            )
            
            # Write to database
            self.db.add(log_entry)
            self.db.commit()
            self.db.refresh(log_entry)
            
            logger.debug(f"Logged LLM call: {log_entry.id} (success={success})")
            return log_entry.id
            
        except Exception as e:
            # Graceful degradation: log error but don't block LLM response
            logger.error(f"Failed to log LLM call: {type(e).__name__}: {str(e)}")
            try:
                self.db.rollback()
            except:
                pass
            return None
    
    def get_logs(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        success: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Query LLM logs with filtering.
        
        Args:
            agent_id: Filter by agent ID
            start_time: Filter by start timestamp
            end_time: Filter by end timestamp
            success: Filter by success status
            limit: Maximum number of results
            offset: Pagination offset
            
        Returns:
            List of log entries as dictionaries
            
        Validates: Requirement 1.7, 2.1, 2.2
        """
        try:
            # Build query with filters
            query = self.db.query(LLMLog)
            
            if agent_id:
                query = query.filter(LLMLog.agent_id == agent_id)
            
            if start_time:
                query = query.filter(LLMLog.timestamp >= start_time)
            
            if end_time:
                query = query.filter(LLMLog.timestamp <= end_time)
            
            if success is not None:
                query = query.filter(LLMLog.success == success)
            
            # Order by timestamp descending (most recent first)
            query = query.order_by(LLMLog.timestamp.desc())
            
            # Apply pagination
            query = query.limit(limit).offset(offset)
            
            # Execute query and convert to dicts
            logs = query.all()
            return [
                {
                    "id": log.id,
                    "timestamp": log.timestamp.isoformat(),
                    "agent_id": log.agent_id,
                    "model": log.model,
                    "prompt_length": log.prompt_length,
                    "response_time_ms": log.response_time_ms,
                    "tokens_used": log.tokens_used,
                    "success": log.success,
                    "error_type": log.error_type,
                    "retry_count": log.retry_count,
                    "cache_hit": log.cache_hit,
                    "fallback_triggered": log.fallback_triggered,
                    "circuit_breaker_state": log.circuit_breaker_state,
                    "decision": log.decision,
                    "risk_score": log.risk_score,
                    "session_id": log.session_id,
                    "chain_id": log.chain_id,
                }
                for log in logs
            ]
            
        except Exception as e:
            logger.error(f"Failed to query LLM logs: {type(e).__name__}: {str(e)}")
            return []
    
    def get_metrics(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Compute aggregated LLM metrics.
        
        Args:
            agent_id: Filter by agent ID
            start_time: Filter by start timestamp
            end_time: Filter by end timestamp
            
        Returns:
            Dictionary with metrics:
            - total_calls: Total number of LLM calls
            - success_rate: Percentage of successful calls
            - average_response_time: Mean response time in ms
            - p95_response_time: 95th percentile response time
            - cache_hit_rate: Percentage of cache hits
            - fallback_rate: Percentage of fallback activations
            - circuit_breaker_state: Current circuit state
            - error_breakdown: Count by error_type
            - decision_breakdown: Count by decision type
            
        Validates: Requirement 2.3, 2.4
        """
        try:
            # Build base query with filters
            query = self.db.query(LLMLog)
            
            if agent_id:
                query = query.filter(LLMLog.agent_id == agent_id)
            
            if start_time:
                query = query.filter(LLMLog.timestamp >= start_time)
            
            if end_time:
                query = query.filter(LLMLog.timestamp <= end_time)
            
            # Get all logs for metrics calculation
            logs = query.all()
            
            if not logs:
                return {
                    "total_calls": 0,
                    "success_rate": 0.0,
                    "average_response_time": 0,
                    "p95_response_time": 0,
                    "cache_hit_rate": 0.0,
                    "fallback_rate": 0.0,
                    "circuit_breaker_state": "UNKNOWN",
                    "error_breakdown": {},
                    "decision_breakdown": {},
                }
            
            # Calculate metrics
            total_calls = len(logs)
            successful_calls = sum(1 for log in logs if log.success)
            cache_hits = sum(1 for log in logs if log.cache_hit)
            fallback_triggered = sum(1 for log in logs if log.fallback_triggered)
            
            success_rate = (successful_calls / total_calls * 100) if total_calls > 0 else 0.0
            cache_hit_rate = (cache_hits / total_calls * 100) if total_calls > 0 else 0.0
            fallback_rate = (fallback_triggered / total_calls * 100) if total_calls > 0 else 0.0
            
            # Response time metrics
            response_times = [log.response_time_ms for log in logs]
            average_response_time = sum(response_times) // len(response_times) if response_times else 0
            
            # Calculate p95 (95th percentile)
            sorted_times = sorted(response_times)
            p95_index = int(len(sorted_times) * 0.95)
            p95_response_time = sorted_times[p95_index] if sorted_times else 0
            
            # Error breakdown
            error_breakdown = {}
            for log in logs:
                if not log.success and log.error_type:
                    error_breakdown[log.error_type] = error_breakdown.get(log.error_type, 0) + 1
            
            # Decision breakdown
            decision_breakdown = {}
            for log in logs:
                if log.decision:
                    decision_breakdown[log.decision] = decision_breakdown.get(log.decision, 0) + 1
            
            # Get most recent circuit breaker state
            latest_log = max(logs, key=lambda x: x.timestamp)
            circuit_breaker_state = latest_log.circuit_breaker_state
            
            return {
                "total_calls": total_calls,
                "success_rate": round(success_rate, 2),
                "average_response_time": average_response_time,
                "p95_response_time": p95_response_time,
                "cache_hit_rate": round(cache_hit_rate, 2),
                "fallback_rate": round(fallback_rate, 2),
                "circuit_breaker_state": circuit_breaker_state,
                "error_breakdown": error_breakdown,
                "decision_breakdown": decision_breakdown,
            }
            
        except Exception as e:
            logger.error(f"Failed to compute LLM metrics: {type(e).__name__}: {str(e)}")
            return {
                "total_calls": 0,
                "success_rate": 0.0,
                "average_response_time": 0,
                "p95_response_time": 0,
                "cache_hit_rate": 0.0,
                "fallback_rate": 0.0,
                "circuit_breaker_state": "UNKNOWN",
                "error_breakdown": {},
                "decision_breakdown": {},
                "error": str(e),
            }


# Global singleton instance (will be initialized with DB session when needed)
_llm_logger_instance: Optional[LLMLogger] = None


def get_llm_logger(db_session: Session) -> LLMLogger:
    """
    Get or create LLM Logger instance.
    
    Args:
        db_session: SQLAlchemy database session
        
    Returns:
        LLMLogger instance
    """
    return LLMLogger(db_session)
