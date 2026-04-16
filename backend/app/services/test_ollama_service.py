"""
Unit tests for OllamaService circuit breaker implementation.
Tests Task 1.1: Circuit breaker pattern with state transitions.
"""

import pytest
import time
from datetime import datetime, timedelta
from app.services.ollama_service import CircuitBreaker, CircuitState, OllamaService


class TestCircuitBreaker:
    """Test circuit breaker state machine."""
    
    def test_initial_state_is_closed(self):
        """Circuit breaker should start in CLOSED state."""
        cb = CircuitBreaker()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
        assert cb.success_count == 0
        assert cb.total_calls == 0
    
    def test_record_success_increments_counters(self):
        """Recording success should increment success and total counters."""
        cb = CircuitBreaker()
        cb.record_success()
        
        assert cb.success_count == 1
        assert cb.total_calls == 1
        assert cb.failure_count == 0
        assert cb.state == CircuitState.CLOSED
    
    def test_record_failure_increments_counters(self):
        """Recording failure should increment failure and total counters."""
        cb = CircuitBreaker()
        cb.record_failure()
        
        assert cb.failure_count == 1
        assert cb.total_calls == 1
        assert cb.success_count == 0
    
    def test_circuit_opens_after_threshold_failures(self):
        """Circuit should transition to OPEN after 3 consecutive failures."""
        cb = CircuitBreaker(failure_threshold=3)
        
        # First failure
        cb.record_failure()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 1
        
        # Second failure
        cb.record_failure()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 2
        
        # Third failure - should open circuit
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.failure_count == 3
    
    def test_should_attempt_call_when_closed(self):
        """Should allow calls when circuit is CLOSED."""
        cb = CircuitBreaker()
        assert cb.should_attempt_call() is True
    
    def test_should_not_attempt_call_when_open(self):
        """Should block calls when circuit is OPEN (before timeout)."""
        cb = CircuitBreaker(failure_threshold=1, timeout=60)
        cb.record_failure()
        
        assert cb.state == CircuitState.OPEN
        assert cb.should_attempt_call() is False
    
    def test_circuit_transitions_to_half_open_after_timeout(self):
        """Circuit should transition to HALF_OPEN after timeout expires."""
        cb = CircuitBreaker(failure_threshold=1, timeout=1)  # 1 second timeout
        
        # Open the circuit
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        
        # Manually set last_failure_time to 2 seconds ago
        cb.last_failure_time = datetime.utcnow() - timedelta(seconds=2)
        
        # Should transition to HALF_OPEN
        assert cb.should_attempt_call() is True
        assert cb.state == CircuitState.HALF_OPEN
    
    def test_half_open_to_closed_on_success(self):
        """Circuit should transition from HALF_OPEN to CLOSED on success."""
        cb = CircuitBreaker(failure_threshold=1)
        
        # Open the circuit
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        
        # Manually transition to HALF_OPEN
        cb.state = CircuitState.HALF_OPEN
        
        # Record success - should close circuit
        cb.record_success()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
    
    def test_half_open_to_open_on_failure(self):
        """Circuit should transition from HALF_OPEN back to OPEN on failure."""
        cb = CircuitBreaker(failure_threshold=1)
        
        # Open the circuit
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        
        # Manually transition to HALF_OPEN
        cb.state = CircuitState.HALF_OPEN
        cb.failure_count = 0  # Reset for clean test
        
        # Record failure - should reopen circuit
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
    
    def test_reset_circuit(self):
        """Reset should return circuit to CLOSED state."""
        cb = CircuitBreaker(failure_threshold=1)
        
        # Open the circuit
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.failure_count == 1
        
        # Reset
        cb.reset()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
        assert cb.last_failure_time is None
    
    def test_get_stats(self):
        """get_stats should return circuit breaker statistics."""
        cb = CircuitBreaker()
        cb.record_success()
        cb.record_failure()
        
        stats = cb.get_stats()
        
        assert stats["state"] == "CLOSED"
        assert stats["total_calls"] == 2
        assert stats["success_count"] == 1
        assert stats["failure_count"] == 1
        assert "last_failure_time" in stats


class TestOllamaService:
    """Test OllamaService initialization and configuration."""
    
    def test_service_initialization_with_defaults(self):
        """Service should initialize with default configuration."""
        service = OllamaService()
        
        assert service.base_url == "http://localhost:11434"
        assert service.model == "llama3"
        assert service.timeout == 30
        assert service.max_retries == 3
        assert service.cache_size == 100
        assert service.cache_ttl == 300
        assert service.circuit_breaker is not None
    
    def test_service_initialization_with_custom_values(self):
        """Service should accept custom configuration values."""
        service = OllamaService(
            base_url="http://custom:8080",
            model="mistral",
            timeout=60,
            max_retries=5,
            cache_size=200,
            cache_ttl=600,
        )
        
        assert service.base_url == "http://custom:8080"
        assert service.model == "mistral"
        assert service.timeout == 60
        assert service.max_retries == 5
        assert service.cache_size == 200
        assert service.cache_ttl == 600
    
    def test_is_available_returns_false_when_circuit_open(self):
        """is_available should return False when circuit is OPEN."""
        service = OllamaService()
        
        # Open the circuit
        service.circuit_breaker.state = CircuitState.OPEN
        
        assert service.is_available() is False
    
    def test_is_available_returns_true_when_circuit_closed(self):
        """is_available should return True when circuit is CLOSED."""
        service = OllamaService()
        
        assert service.circuit_breaker.state == CircuitState.CLOSED
        assert service.is_available() is True
    
    def test_get_circuit_state(self):
        """get_circuit_state should return current state as string."""
        service = OllamaService()
        
        assert service.get_circuit_state() == "CLOSED"
        
        service.circuit_breaker.state = CircuitState.OPEN
        assert service.get_circuit_state() == "OPEN"
        
        service.circuit_breaker.state = CircuitState.HALF_OPEN
        assert service.get_circuit_state() == "HALF_OPEN"
    
    def test_get_stats(self):
        """get_stats should return service and circuit breaker statistics."""
        service = OllamaService()
        
        stats = service.get_stats()
        
        assert "service" in stats
        assert "circuit_breaker" in stats
        assert "configuration" in stats
        
        assert stats["configuration"]["base_url"] == "http://localhost:11434"
        assert stats["configuration"]["model"] == "llama3"
        assert stats["circuit_breaker"]["state"] == "CLOSED"
    
    def test_reset_circuit(self):
        """reset_circuit should reset the circuit breaker."""
        service = OllamaService()
        
        # Open the circuit
        service.circuit_breaker.state = CircuitState.OPEN
        service.circuit_breaker.failure_count = 5
        
        # Reset
        service.reset_circuit()
        
        assert service.circuit_breaker.state == CircuitState.CLOSED
        assert service.circuit_breaker.failure_count == 0


class TestCallWithRetry:
    """Test retry logic with exponential backoff."""
    
    def test_call_with_retry_succeeds_on_first_attempt(self):
        """Should return result immediately if first attempt succeeds."""
        service = OllamaService()
        
        def successful_func():
            return "success"
        
        result = service.call_with_retry(successful_func, "test_operation")
        assert result == "success"
    
    def test_call_with_retry_succeeds_after_failures(self):
        """Should retry and succeed after transient failures."""
        service = OllamaService()
        
        # Create a function that fails twice then succeeds
        call_count = {"count": 0}
        
        def flaky_func():
            call_count["count"] += 1
            if call_count["count"] < 3:
                raise ConnectionError("Connection failed")
            return "success"
        
        result = service.call_with_retry(flaky_func, "test_operation")
        assert result == "success"
        assert call_count["count"] == 3
    
    def test_call_with_retry_handles_connection_error(self):
        """Should retry on ConnectionError and eventually raise if all fail."""
        service = OllamaService()
        
        def failing_func():
            raise ConnectionError("Connection refused")
        
        with pytest.raises(ConnectionError, match="Connection refused"):
            service.call_with_retry(failing_func, "test_operation")
    
    def test_call_with_retry_handles_timeout_error(self):
        """Should retry on TimeoutError and eventually raise if all fail."""
        service = OllamaService()
        
        def timeout_func():
            raise TimeoutError("Request timed out")
        
        with pytest.raises(TimeoutError, match="Request timed out"):
            service.call_with_retry(timeout_func, "test_operation")
    
    def test_call_with_retry_uses_exponential_backoff(self):
        """Should use exponential backoff delays: 1s, 2s, 4s."""
        service = OllamaService()
        
        call_times = []
        
        def failing_func():
            call_times.append(time.time())
            raise ConnectionError("Connection failed")
        
        try:
            service.call_with_retry(failing_func, "test_operation")
        except ConnectionError:
            pass
        
        # Should have 3 attempts
        assert len(call_times) == 3
        
        # Check delays between attempts (with some tolerance for execution time)
        delay1 = call_times[1] - call_times[0]
        delay2 = call_times[2] - call_times[1]
        
        # Allow 0.1s tolerance for execution overhead
        assert 0.9 <= delay1 <= 1.2, f"First delay should be ~1s, got {delay1}s"
        assert 1.9 <= delay2 <= 2.2, f"Second delay should be ~2s, got {delay2}s"
    
    def test_call_with_retry_respects_max_retries(self):
        """Should attempt exactly max_retries times."""
        service = OllamaService(max_retries=3)
        
        call_count = {"count": 0}
        
        def failing_func():
            call_count["count"] += 1
            raise ConnectionError("Connection failed")
        
        try:
            service.call_with_retry(failing_func, "test_operation")
        except ConnectionError:
            pass
        
        # Should attempt exactly 3 times
        assert call_count["count"] == 3
    
    def test_call_with_retry_does_not_retry_other_exceptions(self):
        """Should not retry exceptions other than ConnectionError and TimeoutError."""
        service = OllamaService()
        
        call_count = {"count": 0}
        
        def other_error_func():
            call_count["count"] += 1
            raise ValueError("Invalid value")
        
        with pytest.raises(ValueError, match="Invalid value"):
            service.call_with_retry(other_error_func, "test_operation")
        
        # Should only attempt once (no retries for ValueError)
        assert call_count["count"] == 1
