"""Quick diagnostic test to identify critical bugs"""
import requests
import json

BASE_URL = "http://localhost:8000"

bugs = []
warnings = []
passed = 0

def test(name, method, endpoint, data=None, expected_status=200):
    global passed
    try:
        url = f"{BASE_URL}{endpoint}"
        if method == "GET":
            r = requests.get(url, timeout=5)
        else:
            r = requests.post(url, json=data, timeout=5)
            
        if r.status_code == expected_status:
            passed += 1
            print(f"✅ {name}")
            return r.json() if r.status_code == 200 else None
        else:
            bugs.append(f"{name}: Expected {expected_status}, got {r.status_code}")
            print(f"❌ {name}: Status {r.status_code}")
            return None
    except Exception as e:
        bugs.append(f"{name}: {str(e)}")
        print(f"❌ {name}: {str(e)}")
        return None

print("QUICK DIAGNOSTIC TEST\n")

# Critical endpoints
test("Health", "GET", "/health")
test("Agent Health", "GET", "/agent/health")
test("Agent Run - Safe", "POST", "/agent/run", {"input": "Read data"})
test("Agent Run - Dangerous", "POST", "/agent/run", {"input": "Delete all data"})
test("Empty Input", "POST", "/agent/run", {"input": ""}, 422)
test("Audit History", "GET", "/api/v1/audit/history")
test("Risk Evaluate", "POST", "/api/v1/risk/evaluate", {"action": "test"})

print(f"\n✅ Passed: {passed}")
print(f"❌ Bugs: {len(bugs)}")
if bugs:
    print("\nBUGS FOUND:")
    for bug in bugs:
        print(f"  - {bug}")
