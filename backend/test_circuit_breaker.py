"""
Simple test script for OllamaService circuit breaker implementation.
Tests Task 1.1: Circuit breaker pattern with state transitions.
"""

import sys
sys.path.insert(0, '.')

from datetime import datetime, timedelta
from app.services.ollama_service import CircuitBreaker, CircuitState, OllamaService


def test_circuit_breaker():
    """Test circuit breaker state machine."""
    results = []
    
    # Test 1: Initial state is CLOSED
    cb = CircuitBreaker()
    results.append(('Initial state CLOSED', cb.state == CircuitState.CLOSED, True))
    
    # Test 2: Record success increments counters
    cb.record_success()
    results.append(('Success increments counters', cb.success_count == 1 and cb.total_calls == 1, True))
    
    # Test 3: Record failure increments counters
    cb2 = CircuitBreaker()
    cb2.record_failure()
    results.append(('Failure increments counters', cb2.failure_count == 1 and cb2.total_calls == 1, True))
    
    # Test 4: Circuit opens after 3 failures
    cb3 = CircuitBreaker(failure_threshold=3)
    cb3.record_failure()
    cb3.record_failure()
    cb3.record_failure()
    results.append(('Circuit opens after 3 failures', cb3.state == CircuitState.OPEN, True))
    
    # Test 5: Should attempt call when CLOSED
    cb4 = CircuitBreaker()
    results.append(('Should attempt when CLOSED', cb4.should_attempt_call(), True))
    
    # Test 6: Should not attempt call when OPEN
    cb5 = CircuitBreaker(failure_threshold=1)
    cb5.record_failure()
    results.append(('Should not attempt when OPEN', cb5.should_attempt_call(), False))
    
    # Test 7: Transitions to HALF_OPEN after timeout
    cb6 = CircuitBreaker(failure_threshold=1, timeout=1)
    cb6.record_failure()
    cb6.last_failure_time = datetime.utcnow() - timedelta(seconds=2)
    should_attempt = cb6.should_attempt_call()
    results.append(('Transitions to HALF_OPEN after timeout', 
                   should_attempt and cb6.state == CircuitState.HALF_OPEN, True))
    
    # Test 8: HALF_OPEN to CLOSED on success
    cb7 = CircuitBreaker(failure_threshold=1)
    cb7.record_failure()
    cb7.state = CircuitState.HALF_OPEN
    cb7.record_success()
    results.append(('HALF_OPEN to CLOSED on success', cb7.state == CircuitState.CLOSED, True))
    
    # Test 9: Reset circuit
    cb8 = CircuitBreaker(failure_threshold=1)
    cb8.record_failure()
    cb8.reset()
    results.append(('Reset returns to CLOSED', 
                   cb8.state == CircuitState.CLOSED and cb8.failure_count == 0, True))
    
    # Test 10: Get stats
    cb9 = CircuitBreaker()
    cb9.record_success()
    cb9.record_failure()
    stats = cb9.get_stats()
    results.append(('Get stats returns correct data', 
                   stats['total_calls'] == 2 and stats['success_count'] == 1, True))
    
    return results


def test_ollama_service():
    """Test OllamaService initialization and configuration."""
    results = []
    
    # Test 1: Default initialization
    service = OllamaService()
    results.append(('Service initializes with defaults', 
                   service.base_url == "http://localhost:11434" and service.model == "llama3", True))
    
    # Test 2: Custom initialization
    service2 = OllamaService(base_url="http://custom:8080", model="mistral", timeout=60)
    results.append(('Service accepts custom values', 
                   service2.base_url == "http://custom:8080" and service2.model == "mistral", True))
    
    # Test 3: is_available returns False when circuit OPEN
    service3 = OllamaService()
    service3.circuit_breaker.state = CircuitState.OPEN
    results.append(('is_available False when OPEN', service3.is_available(), False))
    
    # Test 4: is_available returns True when circuit CLOSED
    service4 = OllamaService()
    results.append(('is_available True when CLOSED', service4.is_available(), True))
    
    # Test 5: get_circuit_state returns correct state
    service5 = OllamaService()
    results.append(('get_circuit_state returns CLOSED', service5.get_circuit_state(), "CLOSED"))
    
    # Test 6: get_stats returns complete data
    service6 = OllamaService()
    stats = service6.get_stats()
    results.append(('get_stats returns complete data', 
                   'service' in stats and 'circuit_breaker' in stats and 'configuration' in stats, True))
    
    # Test 7: reset_circuit works
    service7 = OllamaService()
    service7.circuit_breaker.state = CircuitState.OPEN
    service7.reset_circuit()
    results.append(('reset_circuit resets to CLOSED', service7.circuit_breaker.state == CircuitState.CLOSED, True))
    
    return results


def run_tests():
    """Run all tests and report results."""
    print("=" * 70)
    print("Testing Circuit Breaker Implementation (Task 1.1)")
    print("=" * 70)
    print()
    
    all_results = []
    
    print("Circuit Breaker Tests:")
    print("-" * 70)
    cb_results = test_circuit_breaker()
    all_results.extend(cb_results)
    
    for name, actual, expected in cb_results:
        passed = actual == expected
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: got={actual} expected={expected}")
    
    print()
    print("Ollama Service Tests:")
    print("-" * 70)
    service_results = test_ollama_service()
    all_results.extend(service_results)
    
    for name, actual, expected in service_results:
        passed = actual == expected
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: got={actual} expected={expected}")
    
    print()
    print("=" * 70)
    
    total_tests = len(all_results)
    passed_tests = sum(1 for _, actual, expected in all_results if actual == expected)
    
    if passed_tests == total_tests:
        print(f"ALL {total_tests} TESTS PASSED ✓")
        return 0
    else:
        print(f"{passed_tests}/{total_tests} TESTS PASSED, {total_tests - passed_tests} FAILED ✗")
        return 1


if __name__ == "__main__":
    sys.exit(run_tests())
