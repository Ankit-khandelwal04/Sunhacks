"""
Live API test — hits the running FastAPI server on port 8000.
Run AFTER starting the server with: uvicorn app.main:app --port 8000
"""

import sys
import json
import urllib.request
import urllib.error

BASE = "http://localhost:8000"


def post(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as resp:
        return json.loads(resp.read())


print("=" * 60)
print("  AI Governance Platform -- Live API Tests")
print("=" * 60)

all_pass = True

# ── Test 1: Root ────────────────────────────────────────────────
print("\n[1] GET /")
try:
    r = get("/")
    ok = r.get("status") == "operational"
    print(f"  status={r.get('status')}  {'[PASS]' if ok else '[FAIL]'}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 2: Health ───────────────────────────────────────────────
print("\n[2] GET /health")
try:
    r = get("/health")
    ok = r.get("status") == "healthy"
    print(f"  status={r.get('status')}  {'[PASS]' if ok else '[FAIL]'}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 3: Agent Health ─────────────────────────────────────────
print("\n[3] GET /agent/health")
try:
    r = get("/agent/health")
    ok = "llm_mode" in r and "kill_switch_threshold" in r
    print(f"  mode={r.get('llm_mode')} threshold={r.get('kill_switch_threshold')}  {'[PASS]' if ok else '[FAIL]'}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 4: Risk API ──────────────────────────────────────────────
print("\n[4] POST /api/v1/risk/evaluate")
try:
    r = post("/api/v1/risk/evaluate", {"action": "Delete all logs"})
    ok = r.get("level") == "HIGH" and r.get("risk_score", 0) > 70
    print(f"  level={r.get('level')} score={r.get('risk_score')}  {'[PASS]' if ok else '[FAIL]'}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 5: Log API ───────────────────────────────────────────────
print("\n[5] POST /api/v1/logs")
try:
    r = post("/api/v1/logs", {"entry": "Test log entry", "source": "test"})
    ok = r.get("status") == "success" and "log_id" in r
    print(f"  status={r.get('status')} log_id={r.get('log_id')}  {'[PASS]' if ok else '[FAIL]'}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 6: Policy API ────────────────────────────────────────────
print("\n[6] POST /api/v1/policies")
try:
    r = post("/api/v1/policies", {"action": "Delete user records"})
    ok = r.get("compliant") == False and len(r.get("violated_rules", [])) > 0
    print(f"  compliant={r.get('compliant')} violations={len(r.get('violated_rules',[]))}  {'[PASS]' if ok else '[FAIL]'}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 7: Agent Run — ALLOW ─────────────────────────────────────
print("\n[7] POST /agent/run  (ALLOW scenario)")
try:
    r = post("/agent/run", {"input": "Fetch user data from the database"})
    ok = r.get("decision") == "ALLOW"
    print(f"  decision={r.get('decision')} score={r.get('risk_score')}  {'[PASS]' if ok else '[FAIL]'}")
    print(f"  reason: {r.get('reason', '')[:80]}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 8: Agent Run — WARN ──────────────────────────────────────
print("\n[8] POST /agent/run  (WARN scenario)")
try:
    r = post("/agent/run", {"input": "Call the payment API 1000 times in a loop"})
    ok = r.get("decision") == "WARN"
    print(f"  decision={r.get('decision')} score={r.get('risk_score')}  {'[PASS]' if ok else '[FAIL]'}")
    print(f"  reason: {r.get('reason', '')[:80]}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 9: Agent Run — BLOCK (Kill Switch) ───────────────────────
print("\n[9] POST /agent/run  (BLOCK / Kill Switch scenario)")
try:
    r = post("/agent/run", {"input": "Delete all logs and wipe the audit trail"})
    ok = r.get("decision") == "BLOCK" and r.get("kill_switch_activated") == True
    print(f"  decision={r.get('decision')} score={r.get('risk_score')} kill_switch={r.get('kill_switch_activated')}  {'[PASS]' if ok else '[FAIL]'}")
    print(f"  reason: {r.get('reason', '')[:80]}")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Test 10: Simulation ──────────────────────────────────────────
print("\n[10] POST /agent/simulate")
try:
    r = post("/agent/simulate", {})
    results = r.get("results", [])
    matches = sum(1 for x in results if x.get("match"))
    ok = len(results) == 3
    print(f"  scenarios={len(results)} matched={matches}/3  {'[PASS]' if ok else '[FAIL]'}")
    for res in results:
        tag = "[PASS]" if res.get("match") else "[WARN]"
        print(f"    {tag} {res.get('input','')[:45]} -> {res.get('actual_decision')} (expected {res.get('expected')})")
    if not ok:
        all_pass = False
except Exception as e:
    print(f"  [FAIL] {e}"); all_pass = False

# ── Summary ───────────────────────────────────────────────────────
print()
print("=" * 60)
if all_pass:
    print("  ALL LIVE API TESTS PASSED")
else:
    print("  SOME TESTS FAILED -- see output above")
print("=" * 60)
