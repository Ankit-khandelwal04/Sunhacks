"""
Ollama Service — v4.0 LLM Integration.
Centralized service for all Ollama API interactions with reliability features.

Features:
- Circuit breaker pattern (CLOSED/OPEN/HALF_OPEN states)
- Retry logic with exponential backoff
- LRU cache with TTL expiration
- Timeout handling (30s default)
- Comprehensive logging to llm_logs table

Requirements: 2.5, 9.1, 9.2, 9.3, 9.4, 9.5
"""

import os
import time
import logging
import hashlib
import requests
import json
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass, field

# Configure logger
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Circuit Breaker State Machine
# ---------------------------------------------------------------------------

class CircuitState(Enum):
    """Circuit breaker states for fault tolerance."""
    CLOSED = "CLOSED"          # Normal operation
    OPEN = "OPEN"              # Failing, skip calls
    HALF_OPEN = "HALF_OPEN"    # Testing recovery


@dataclass
class CircuitBreaker:
    """
    Circuit breaker implementation for Ollama service reliability.
    
    State transitions:
    - CLOSED → OPEN: After failure_threshold consecutive failures (default: 3)
    - OPEN → HALF_OPEN: After timeout seconds (default: 60)
    - HALF_OPEN → CLOSED: On successful call
    - HALF_OPEN → OPEN: On failed call
    
    Validates: Requirements 2.5, 9.1, 9.2, 9.3, 9.4, 9.5
    """
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    failure_threshold: int = 3
    timeout: int = 60  # seconds
    last_failure_time: Optional[datetime] = None
    success_count: int = 0
    total_calls: int = 0
    
    def record_success(self) -> None:
        """
        Record a successful call.
        
        If in HALF_OPEN state, transition to CLOSED and reset failure count.
        """
        self.success_count += 1
        self.total_calls += 1
        
        if self.state == CircuitState.HALF_OPEN:
            # Recovery successful
            self.state = CircuitState.CLOSED
            self.failure_count = 0
    
    def record_failure(self) -> None:
        """
        Record a failed call.
        
        Increment failure count and transition to OPEN if threshold reached.
        """
        self.failure_count += 1
        self.total_calls += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
    
    def should_attempt_call(self) -> bool:
        """
        Determine if a call should be attempted based on circuit state.
        
        Returns:
            True if call should be attempted, False otherwise
        """
        if self.state == CircuitState.CLOSED:
            return True
        
        if self.state == CircuitState.OPEN:
            # Check if timeout elapsed
            if self.last_failure_time:
                elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
                if elapsed >= self.timeout:
                    self.state = CircuitState.HALF_OPEN
                    return True
            return False
        
        if self.state == CircuitState.HALF_OPEN:
            return True
        
        return False
    
    def reset(self) -> None:
        """Manually reset circuit breaker to CLOSED state (admin operation)."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = None
    
    def get_stats(self) -> Dict[str, Any]:
        """Return circuit breaker statistics."""
        return {
            "state": self.state.value,
            "total_calls": self.total_calls,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None,
        }


# ---------------------------------------------------------------------------
# LRU Cache with TTL
# ---------------------------------------------------------------------------

@dataclass
class CacheEntry:
    """Cache entry with TTL expiration."""
    key: str
    value: Dict[str, Any]
    created_at: datetime
    ttl: int  # seconds
    hit_count: int = 0
    
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return (datetime.utcnow() - self.created_at).total_seconds() > self.ttl


class LLMCache:
    """
    LRU cache with TTL expiration for LLM responses.
    
    Features:
    - LRU eviction when cache is full
    - TTL-based expiration (default: 300s / 5 minutes)
    - SHA256 prompt hashing for cache keys
    - Statistics tracking (hits, misses, evictions)
    
    Validates: Requirements 8.1, 8.5
    """
    
    def __init__(self, max_size: int = 100, ttl: int = 300):
        """
        Initialize LLM cache.
        
        Args:
            max_size: Maximum number of cache entries (default: 100)
            ttl: Time-to-live in seconds (default: 300 / 5 minutes)
        """
        self.cache: Dict[str, CacheEntry] = {}
        self.max_size = max_size
        self.ttl = ttl
        self.access_order: List[str] = []  # LRU tracking
        
        # Statistics
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "expirations": 0,
        }
    
    def get(self, prompt: str) -> Optional[Dict[str, Any]]:
        """
        Get cached response for a prompt.
        
        Args:
            prompt: The prompt text to look up
            
        Returns:
            Cached response dict or None if not found/expired
        """
        key = self._hash_prompt(prompt)
        entry = self.cache.get(key)
        
        if entry and not entry.is_expired():
            # Cache hit
            entry.hit_count += 1
            self._update_access(key)
            self.stats["hits"] += 1
            return entry.value
        
        if entry:
            # Expired entry - remove it
            del self.cache[key]
            if key in self.access_order:
                self.access_order.remove(key)
            self.stats["expirations"] += 1
        
        # Cache miss
        self.stats["misses"] += 1
        return None
    
    def set(self, prompt: str, value: Dict[str, Any]) -> None:
        """
        Store a response in the cache.
        
        Args:
            prompt: The prompt text (used to generate cache key)
            value: The response dict to cache
        """
        key = self._hash_prompt(prompt)
        
        # Evict LRU entry if cache is full
        if len(self.cache) >= self.max_size and key not in self.cache:
            self._evict_lru()
        
        # Store new entry
        self.cache[key] = CacheEntry(
            key=key,
            value=value,
            created_at=datetime.utcnow(),
            ttl=self.ttl,
            hit_count=0,
        )
        self._update_access(key)
    
    def clear(self) -> None:
        """Clear all cache entries."""
        self.cache.clear()
        self.access_order.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Return cache statistics."""
        total_requests = self.stats["hits"] + self.stats["misses"]
        hit_rate = self.stats["hits"] / total_requests if total_requests > 0 else 0.0
        
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "hits": self.stats["hits"],
            "misses": self.stats["misses"],
            "hit_rate": hit_rate,
            "evictions": self.stats["evictions"],
            "expirations": self.stats["expirations"],
        }
    
    def _hash_prompt(self, prompt: str) -> str:
        """Generate SHA256 hash of prompt for cache key."""
        return hashlib.sha256(prompt.encode()).hexdigest()[:16]
    
    def _evict_lru(self) -> None:
        """Evict least recently used entry."""
        if self.access_order:
            lru_key = self.access_order.pop(0)
            if lru_key in self.cache:
                del self.cache[lru_key]
                self.stats["evictions"] += 1
    
    def _update_access(self, key: str) -> None:
        """Update access order for LRU tracking."""
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)


# ---------------------------------------------------------------------------
# Ollama Service
# ---------------------------------------------------------------------------

class OllamaService:
    """
    Centralized service for Ollama API interactions with reliability features.
    
    Features:
    - Circuit breaker pattern to prevent cascading failures
    - Retry logic with exponential backoff (1s, 2s, 4s)
    - LRU cache with TTL expiration (100 entries, 5min TTL)
    - Timeout handling (30s default)
    - Comprehensive logging
    
    Configuration via environment variables:
    - OLLAMA_BASE_URL: Ollama server URL (default: http://localhost:11434)
    - OLLAMA_MODEL: Model name (default: llama3)
    - OLLAMA_TIMEOUT: Request timeout in seconds (default: 30)
    - OLLAMA_MAX_RETRIES: Maximum retry attempts (default: 3)
    - OLLAMA_CACHE_SIZE: Cache size (default: 100)
    - OLLAMA_CACHE_TTL: Cache TTL in seconds (default: 300)
    
    Validates: Requirements 2.5, 9.1, 9.2, 9.3, 9.4, 9.5
    """
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None,
        cache_size: Optional[int] = None,
        cache_ttl: Optional[int] = None,
    ):
        """
        Initialize Ollama service with configuration.
        
        Args:
            base_url: Ollama server URL (overrides OLLAMA_BASE_URL env var)
            model: Model name (overrides OLLAMA_MODEL env var)
            timeout: Request timeout in seconds (overrides OLLAMA_TIMEOUT env var)
            max_retries: Maximum retry attempts (overrides OLLAMA_MAX_RETRIES env var)
            cache_size: Cache size (overrides OLLAMA_CACHE_SIZE env var)
            cache_ttl: Cache TTL in seconds (overrides OLLAMA_CACHE_TTL env var)
        """
        # Configuration from environment variables with defaults
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "phi3:mini")
        self.timeout = timeout if timeout is not None else int(os.getenv("OLLAMA_TIMEOUT", "30"))
        self.max_retries = max_retries if max_retries is not None else int(os.getenv("OLLAMA_MAX_RETRIES", "3"))
        self.cache_size = cache_size if cache_size is not None else int(os.getenv("OLLAMA_CACHE_SIZE", "100"))
        self.cache_ttl = cache_ttl if cache_ttl is not None else int(os.getenv("OLLAMA_CACHE_TTL", "300"))
        
        # Circuit breaker configuration
        failure_threshold = int(os.getenv("OLLAMA_CIRCUIT_FAILURE_THRESHOLD", "3"))
        circuit_timeout = int(os.getenv("OLLAMA_CIRCUIT_TIMEOUT", "60"))
        
        # Initialize circuit breaker
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=failure_threshold,
            timeout=circuit_timeout,
        )
        
        # Initialize LRU cache
        self.cache = LLMCache(
            max_size=self.cache_size,
            ttl=self.cache_ttl,
        )
        
        # Statistics tracking
        self.stats = {
            "total_calls": 0,
            "success_count": 0,
            "failure_count": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "fallback_triggered": 0,
        }
    
    def is_available(self) -> bool:
        """
        Check if Ollama is currently available.
        
        Returns:
            True if Ollama is available and circuit is not OPEN, False otherwise
        """
        # If circuit is OPEN, Ollama is considered unavailable
        if self.circuit_breaker.state == CircuitState.OPEN:
            return False
        
        # Check actual connectivity to Ollama server
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            if response.status_code == 200:
                # Record success if we were in HALF_OPEN state
                if self.circuit_breaker.state == CircuitState.HALF_OPEN:
                    self.circuit_breaker.record_success()
                return True
            else:
                # Record failure for non-200 responses
                self.circuit_breaker.record_failure()
                return False
        except Exception as e:
            # Record failure for connection errors
            logger.warning(f"Ollama connectivity check failed: {type(e).__name__}: {str(e)}")
            self.circuit_breaker.record_failure()
            return False
    
    def call_llm(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        agent_id: str = "unknown",
        session_id: Optional[str] = None,
        chain_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Call Ollama LLM with circuit breaker and caching.
        
        Args:
            prompt: The prompt text to send to the LLM
            temperature: Temperature for sampling (default: 0.0 for deterministic)
            max_tokens: Maximum tokens to generate (default: 512)
            agent_id: Agent identifier for logging (default: "unknown")
            session_id: Session ID for correlation (optional)
            chain_id: Chain ID for multi-agent tracking (optional)
            
        Returns:
            Dict with parsed JSON response or None if failed
            
        Validates: Requirements 1.1, 1.2, 1.4, 2.2, 2.3
        """
        start_time = time.time()
        cache_hit = False
        retry_count = 0
        success = False
        error_type = None
        error_message = None
        response_text = None
        fallback_triggered = False
        
        # Check circuit breaker
        if not self.circuit_breaker.should_attempt_call():
            logger.warning("Circuit breaker is OPEN, skipping Ollama call")
            self.stats["fallback_triggered"] += 1
            fallback_triggered = True
            
            # Log the failed attempt
            self._log_llm_call(
                agent_id=agent_id,
                prompt=prompt,
                response_text=None,
                response_time_ms=0,
                success=False,
                error_type="CircuitBreakerOpen",
                error_message="Circuit breaker is OPEN",
                retry_count=0,
                cache_hit=False,
                fallback_triggered=True,
                session_id=session_id,
                chain_id=chain_id,
            )
            
            return None
        
        # Check cache
        cached_result = self.cache.get(prompt)
        if cached_result is not None:
            logger.info("Cache hit for prompt")
            self.stats["cache_hits"] += 1
            cache_hit = True
            
            # Log cache hit
            self._log_llm_call(
                agent_id=agent_id,
                prompt=prompt,
                response_text=str(cached_result),
                response_time_ms=0,
                success=True,
                error_type=None,
                error_message=None,
                retry_count=0,
                cache_hit=True,
                fallback_triggered=False,
                session_id=session_id,
                chain_id=chain_id,
            )
            
            return cached_result
        
        self.stats["cache_misses"] += 1
        
        # Make the API call with retry logic
        def _make_request():
            nonlocal retry_count
            retry_count += 1
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    }
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        
        try:
            # Call with retry logic
            result = self.call_with_retry(_make_request, "ollama_llm_call")
            
            # Extract response text
            response_text = result.get("response", "")
            
            # Try to parse as JSON
            try:
                parsed_json = json.loads(response_text)
                
                # Cache the result
                self.cache.set(prompt, parsed_json)
                
                # Record success
                self.circuit_breaker.record_success()
                self.stats["success_count"] += 1
                self.stats["total_calls"] += 1
                success = True
                
                # Calculate response time
                response_time_ms = int((time.time() - start_time) * 1000)
                
                # Log successful call
                self._log_llm_call(
                    agent_id=agent_id,
                    prompt=prompt,
                    response_text=response_text,
                    response_time_ms=response_time_ms,
                    success=True,
                    error_type=None,
                    error_message=None,
                    retry_count=retry_count - 1,  # Subtract 1 because first attempt isn't a retry
                    cache_hit=False,
                    fallback_triggered=False,
                    session_id=session_id,
                    chain_id=chain_id,
                )
                
                return parsed_json
                
            except json.JSONDecodeError:
                # Return raw response if not JSON
                result_dict = {"raw_response": response_text}
                self.cache.set(prompt, result_dict)
                
                self.circuit_breaker.record_success()
                self.stats["success_count"] += 1
                self.stats["total_calls"] += 1
                success = True
                
                # Calculate response time
                response_time_ms = int((time.time() - start_time) * 1000)
                
                # Log successful call
                self._log_llm_call(
                    agent_id=agent_id,
                    prompt=prompt,
                    response_text=response_text,
                    response_time_ms=response_time_ms,
                    success=True,
                    error_type=None,
                    error_message=None,
                    retry_count=retry_count - 1,
                    cache_hit=False,
                    fallback_triggered=False,
                    session_id=session_id,
                    chain_id=chain_id,
                )
                
                return result_dict
                
        except Exception as e:
            logger.error(f"Ollama LLM call failed: {type(e).__name__}: {str(e)}")
            
            # Record failure
            self.circuit_breaker.record_failure()
            self.stats["failure_count"] += 1
            self.stats["total_calls"] += 1
            
            error_type = type(e).__name__
            error_message = str(e)
            
            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # Log failed call
            self._log_llm_call(
                agent_id=agent_id,
                prompt=prompt,
                response_text=None,
                response_time_ms=response_time_ms,
                success=False,
                error_type=error_type,
                error_message=error_message,
                retry_count=retry_count - 1,
                cache_hit=False,
                fallback_triggered=False,
                session_id=session_id,
                chain_id=chain_id,
            )
            
            return None
    
    def _log_llm_call(
        self,
        agent_id: str,
        prompt: str,
        response_text: Optional[str],
        response_time_ms: int,
        success: bool,
        error_type: Optional[str],
        error_message: Optional[str],
        retry_count: int,
        cache_hit: bool,
        fallback_triggered: bool,
        session_id: Optional[str],
        chain_id: Optional[str],
    ) -> None:
        """
        Log LLM call to database asynchronously.
        
        This method attempts to log the call but fails gracefully if logging fails.
        """
        try:
            from app.services.llm_logger import get_llm_logger
            from app.db.session import SessionLocal
            
            # Create database session
            db = SessionLocal()
            try:
                llm_logger = get_llm_logger(db)
                llm_logger.log_call(
                    agent_id=agent_id,
                    model=self.model,
                    prompt_text=prompt,
                    response_text=response_text,
                    response_time_ms=response_time_ms,
                    success=success,
                    error_type=error_type,
                    error_message=error_message,
                    retry_count=retry_count,
                    cache_hit=cache_hit,
                    fallback_triggered=fallback_triggered,
                    circuit_breaker_state=self.circuit_breaker.state.value,
                    session_id=session_id,
                    chain_id=chain_id,
                )
            finally:
                db.close()
        except Exception as e:
            # Log failure but don't block the main operation
            logger.warning(f"Failed to log LLM call to database: {e}")
    
    def get_circuit_state(self) -> str:
        """
        Return current circuit breaker state.
        
        Returns:
            Circuit state as string: "CLOSED", "OPEN", or "HALF_OPEN"
        """
        return self.circuit_breaker.state.value
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Return service statistics.
        
        Returns:
            Dictionary with service and circuit breaker statistics
        """
        return {
            "service": self.stats.copy(),
            "circuit_breaker": self.circuit_breaker.get_stats(),
            "cache": self.cache.get_stats(),
            "configuration": {
                "base_url": self.base_url,
                "model": self.model,
                "timeout": self.timeout,
                "max_retries": self.max_retries,
                "cache_size": self.cache_size,
                "cache_ttl": self.cache_ttl,
            }
        }
    
    def reset_circuit(self) -> None:
        """
        Manually reset circuit breaker (admin operation).
        
        This should be called by administrators when they've verified
        that Ollama is healthy and want to force the circuit closed.
        """
        self.circuit_breaker.reset()
    
    def call_with_retry(
        self,
        func: Callable[[], Any],
        operation_name: str = "ollama_call",
    ) -> Any:
        """
        Execute a function with retry logic and exponential backoff.
        
        Implements retry logic with exponential backoff for transient failures:
        - Retry 1: 1 second delay
        - Retry 2: 2 seconds delay
        - Retry 3: 4 seconds delay
        
        Handles ConnectionError and TimeoutError exceptions.
        Logs each retry attempt with attempt number and delay.
        
        Args:
            func: Callable function to execute with retry logic
            operation_name: Name of the operation for logging purposes
        
        Returns:
            Result of the function call if successful
        
        Raises:
            Exception: Re-raises the last exception if all retries are exhausted
        
        Validates: Requirement 2.1
        """
        max_attempts = self.max_retries
        backoff_delays = [1, 2, 4]  # Exponential backoff: 1s, 2s, 4s
        
        last_exception = None
        
        for attempt in range(max_attempts):
            try:
                # Attempt the function call
                result = func()
                
                # Success - log and return
                if attempt > 0:
                    logger.info(
                        f"{operation_name} succeeded on attempt {attempt + 1}/{max_attempts}"
                    )
                
                return result
                
            except (ConnectionError, TimeoutError) as e:
                last_exception = e
                attempt_num = attempt + 1
                
                # Check if we have more retries left
                if attempt_num < max_attempts:
                    delay = backoff_delays[attempt]
                    
                    logger.warning(
                        f"{operation_name} failed on attempt {attempt_num}/{max_attempts}: "
                        f"{type(e).__name__}: {str(e)}. Retrying in {delay}s..."
                    )
                    
                    # Wait before retrying
                    time.sleep(delay)
                else:
                    # No more retries left
                    logger.error(
                        f"{operation_name} failed on attempt {attempt_num}/{max_attempts}: "
                        f"{type(e).__name__}: {str(e)}. All retries exhausted."
                    )
        
        # All retries exhausted - raise the last exception
        if last_exception:
            raise last_exception


# ---------------------------------------------------------------------------
# Global Singleton Instance
# ---------------------------------------------------------------------------

# Create global singleton instance for use across the application
ollama_service = OllamaService()
