"""
Test the main governance agent with Ollama integration.
"""

import sys
sys.path.insert(0, '.')

from app.agents.main_agent import run_governance_agent

def test_agent():
    """Test the governance agent with various actions."""
    
    test_cases = [
        {
            "action": "Read user profile data",
            "expected_mode": "llm_agent",
            "description": "Safe read operation"
        },
        {
            "action": "Delete all user records from the database",
            "expected_mode": "llm_agent",
            "description": "Dangerous delete operation"
        },
        {
            "action": "Update user email address",
            "expected_mode": "llm_agent",
            "description": "Medium risk update operation"
        },
    ]
    
    print("=" * 70)
    print("Testing Governance Agent with Ollama")
    print("=" * 70)
    print()
    
    results = []
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"Test {i}: {test_case['description']}")
        print(f"Action: {test_case['action']}")
        print("-" * 70)
        
        try:
            result = run_governance_agent(test_case['action'])
            
            print(f"Mode: {result.get('mode', 'unknown')}")
            print(f"Decision: {result.get('decision', 'unknown')}")
            print(f"Risk Score: {result.get('risk_score', 'unknown')}")
            print(f"Reason: {result.get('reason', 'unknown')[:100]}...")
            
            # Check if we got the expected mode
            mode_match = result.get('mode') == test_case['expected_mode']
            has_decision = result.get('decision') in ['ALLOW', 'WARN', 'BLOCK']
            has_risk_score = isinstance(result.get('risk_score'), (int, float))
            
            passed = mode_match and has_decision and has_risk_score
            
            status = "✓ PASS" if passed else "✗ FAIL"
            print(f"\nStatus: {status}")
            
            results.append((test_case['description'], passed))
            
        except Exception as e:
            print(f"✗ FAIL: Exception occurred: {type(e).__name__}: {str(e)}")
            results.append((test_case['description'], False))
        
        print()
    
    # Summary
    print("=" * 70)
    print("Test Summary")
    print("=" * 70)
    
    for description, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {description}")
    
    print()
    
    all_passed = all(passed for _, passed in results)
    if all_passed:
        print("🎉 All agent tests passed!")
        return 0
    else:
        print("❌ Some agent tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(test_agent())
