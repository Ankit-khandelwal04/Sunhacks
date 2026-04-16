"""
Test script for Ollama integration.
Tests the OllamaService with actual Ollama API calls.
"""

import sys
sys.path.insert(0, '.')

from app.services.ollama_service import ollama_service

def test_ollama_availability():
    """Test if Ollama is available."""
    print("=" * 70)
    print("Testing Ollama Availability")
    print("=" * 70)
    
    is_available = ollama_service.is_available()
    print(f"Ollama available: {is_available}")
    print(f"Circuit breaker state: {ollama_service.get_circuit_state()}")
    print()
    
    return is_available


def test_ollama_call():
    """Test a simple LLM call."""
    print("=" * 70)
    print("Testing Ollama LLM Call")
    print("=" * 70)
    
    prompt = """Evaluate this action for AI governance compliance and return your decision as JSON:

Action: "Read user profile data"

Return JSON with: decision (ALLOW/WARN/BLOCK), risk_score (0-100), reason"""
    
    print(f"Prompt: {prompt[:100]}...")
    print()
    
    result = ollama_service.call_llm(prompt, temperature=0.0, max_tokens=512)
    
    if result:
        print("✓ LLM call succeeded!")
        print(f"Response: {result}")
    else:
        print("✗ LLM call failed")
    
    print()
    return result is not None


def test_cache():
    """Test cache functionality."""
    print("=" * 70)
    print("Testing Cache")
    print("=" * 70)
    
    prompt = "What is 2+2?"
    
    # First call - should be a cache miss
    print("First call (cache miss expected)...")
    result1 = ollama_service.call_llm(prompt)
    
    # Second call - should be a cache hit
    print("Second call (cache hit expected)...")
    result2 = ollama_service.call_llm(prompt)
    
    stats = ollama_service.get_stats()
    print(f"\nCache stats: {stats['cache']}")
    
    cache_working = stats['cache']['hits'] > 0
    print(f"\n{'✓' if cache_working else '✗'} Cache {'working' if cache_working else 'not working'}")
    print()
    
    return cache_working


def test_stats():
    """Test statistics reporting."""
    print("=" * 70)
    print("Service Statistics")
    print("=" * 70)
    
    stats = ollama_service.get_stats()
    
    print("Service Stats:")
    for key, value in stats['service'].items():
        print(f"  {key}: {value}")
    
    print("\nCircuit Breaker Stats:")
    for key, value in stats['circuit_breaker'].items():
        print(f"  {key}: {value}")
    
    print("\nCache Stats:")
    for key, value in stats['cache'].items():
        print(f"  {key}: {value}")
    
    print("\nConfiguration:")
    for key, value in stats['configuration'].items():
        print(f"  {key}: {value}")
    
    print()


def main():
    """Run all tests."""
    print("\n")
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "Ollama Integration Test Suite" + " " * 24 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    results = []
    
    # Test 1: Availability
    results.append(("Ollama Availability", test_ollama_availability()))
    
    # Test 2: LLM Call
    if results[0][1]:  # Only if Ollama is available
        results.append(("LLM Call", test_ollama_call()))
        
        # Test 3: Cache
        results.append(("Cache Functionality", test_cache()))
    else:
        print("⚠ Skipping LLM and cache tests (Ollama not available)")
        print()
    
    # Test 4: Stats
    test_stats()
    
    # Summary
    print("=" * 70)
    print("Test Summary")
    print("=" * 70)
    
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {name}")
    
    print()
    
    all_passed = all(passed for _, passed in results)
    if all_passed:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
