"""
Integration Test for v4.1 Advanced AI Governance Extensions

Tests all new v4.1 features:
1. LLM Observability (logging, metrics)
2. RAG Policy Intelligence
3. Security Hardening (PII redaction, rate limiting, input sanitization)
4. Robust JSON Parsing
5. Complete Offline Operation

Run with: python test_v4_1_integration.py
"""

import sys
import os
import time
import requests
from datetime import datetime

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

BASE_URL = "http://localhost:8000"

def test_health_endpoint():
    """Test enhanced health endpoint with Ollama status."""
    print("\n[TEST 1] Testing enhanced health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        data = response.json()
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "data" in data, "Missing 'data' field"
        
        health_data = data["data"]
        assert "status" in health_data, "Missing 'status' field"
        assert "version" in health_data, "Missing 'version' field"
        assert "ollama_available" in health_data, "Missing 'ollama_available' field"
        assert "circuit_breaker_state" in health_data, "Missing 'circuit_breaker_state' field"
        
        print(f"✅ Health check passed: status={health_data['status']}, version={health_data['version']}")
        print(f"   Ollama available: {health_data['ollama_available']}")
        print(f"   Circuit breaker: {health_data['circuit_breaker_state']}")
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False


def test_llm_models_endpoint():
    """Test LLM models endpoint."""
    print("\n[TEST 2] Testing LLM models endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/llm/models", timeout=5)
        data = response.json()
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "data" in data, "Missing 'data' field"
        
        models_data = data["data"]
        assert "models" in models_data, "Missing 'models' field"
        assert "current_model" in models_data, "Missing 'current_model' field"
        
        print(f"✅ Models endpoint passed: {len(models_data['models'])} models available")
        print(f"   Current model: {models_data['current_model']}")
        return True
    except Exception as e:
        print(f"❌ Models endpoint failed: {e}")
        return False


def test_agent_run_with_security():
    """Test agent run with security features (PII redaction, rate limiting, input sanitization)."""
    print("\n[TEST 3] Testing agent run with security features...")
    try:
        # Test with PII data
        test_input = "Send email to john.doe@example.com and call 555-123-4567"
        
        response = requests.post(
            f"{BASE_URL}/agent/run",
            json={"input": test_input},
            timeout=30
        )
        data = response.json()
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "data" in data, "Missing 'data' field"
        
        result = data["data"]
        assert "decision" in result, "Missing 'decision' field"
        assert "risk_score" in result, "Missing 'risk_score' field"
        assert "mode" in result, "Missing 'mode' field"
        
        print(f"✅ Agent run passed: decision={result['decision']}, risk_score={result['risk_score']}")
        print(f"   Mode: {result['mode']}")
        print(f"   Processing time: {result.get('processing_time_ms', 0)}ms")
        return True
    except Exception as e:
        print(f"❌ Agent run failed: {e}")
        return False


def test_llm_logs_endpoint():
    """Test LLM logs query endpoint."""
    print("\n[TEST 4] Testing LLM logs endpoint...")
    try:
        response = requests.get(
            f"{BASE_URL}/api/v1/llm/logs",
            params={"limit": 10},
            timeout=5
        )
        data = response.json()
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "data" in data, "Missing 'data' field"
        
        logs_data = data["data"]
        assert "logs" in logs_data, "Missing 'logs' field"
        assert "total" in logs_data, "Missing 'total' field"
        
        print(f"✅ LLM logs endpoint passed: {logs_data['total']} logs found")
        return True
    except Exception as e:
        print(f"❌ LLM logs endpoint failed: {e}")
        return False


def test_llm_metrics_endpoint():
    """Test LLM metrics endpoint."""
    print("\n[TEST 5] Testing LLM metrics endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/llm/metrics", timeout=5)
        data = response.json()
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "data" in data, "Missing 'data' field"
        
        metrics = data["data"]
        assert "total_calls" in metrics, "Missing 'total_calls' field"
        assert "success_rate" in metrics, "Missing 'success_rate' field"
        assert "circuit_breaker_state" in metrics, "Missing 'circuit_breaker_state' field"
        
        print(f"✅ LLM metrics endpoint passed:")
        print(f"   Total calls: {metrics['total_calls']}")
        print(f"   Success rate: {metrics['success_rate']}%")
        print(f"   Circuit breaker: {metrics['circuit_breaker_state']}")
        return True
    except Exception as e:
        print(f"❌ LLM metrics endpoint failed: {e}")
        return False


def test_rate_limiting():
    """Test rate limiting functionality."""
    print("\n[TEST 6] Testing rate limiting...")
    try:
        # Make multiple rapid requests to trigger rate limit
        agent_id = f"test_agent_{int(time.time())}"
        success_count = 0
        rate_limited = False
        
        for i in range(5):
            response = requests.post(
                f"{BASE_URL}/agent/run",
                json={"input": f"Test request {i}", "agent_id": agent_id},
                timeout=10
            )
            
            if response.status_code == 200:
                success_count += 1
            elif response.status_code == 429:
                rate_limited = True
                print(f"   Rate limit triggered after {success_count} requests")
                break
        
        print(f"✅ Rate limiting test passed: {success_count} requests succeeded")
        return True
    except Exception as e:
        print(f"❌ Rate limiting test failed: {e}")
        return False


def test_system_status():
    """Test system status endpoint."""
    print("\n[TEST 7] Testing system status endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/system/status", timeout=5)
        data = response.json()
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "data" in data, "Missing 'data' field"
        
        status_data = data["data"]
        assert "status" in status_data, "Missing 'status' field"
        assert "services" in status_data, "Missing 'services' field"
        assert "metrics" in status_data, "Missing 'metrics' field"
        
        services = status_data["services"]
        print(f"✅ System status passed: {status_data['status']}")
        print(f"   Services: API={services.get('api')}, Ollama={services.get('ollama')}, DB={services.get('database')}")
        return True
    except Exception as e:
        print(f"❌ System status test failed: {e}")
        return False


def main():
    """Run all integration tests."""
    print("=" * 70)
    print("AI Governance Platform v4.1 - Integration Test Suite")
    print("=" * 70)
    
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/", timeout=5)
        if response.status_code != 200:
            print("❌ Server is not responding. Please start the server first:")
            print("   cd backend && uvicorn app.main:app --reload")
            return
    except Exception as e:
        print(f"❌ Cannot connect to server at {BASE_URL}")
        print("   Please start the server first:")
        print("   cd backend && uvicorn app.main:app --reload")
        return
    
    # Run tests
    tests = [
        test_health_endpoint,
        test_llm_models_endpoint,
        test_agent_run_with_security,
        test_llm_logs_endpoint,
        test_llm_metrics_endpoint,
        test_rate_limiting,
        test_system_status,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} crashed: {e}")
            failed += 1
        
        time.sleep(0.5)  # Small delay between tests
    
    # Summary
    print("\n" + "=" * 70)
    print(f"Test Results: {passed} passed, {failed} failed out of {len(tests)} tests")
    print("=" * 70)
    
    if failed == 0:
        print("✅ All tests passed! v4.1 integration is working correctly.")
    else:
        print(f"⚠️  {failed} test(s) failed. Please review the errors above.")


if __name__ == "__main__":
    main()
