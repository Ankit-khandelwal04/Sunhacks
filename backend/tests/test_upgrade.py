"""
Upgrade v2.0 validation tests.
Hits the running server and verifies all new capabilities.
"""

import sys
import json
import urllib.request

BASE = "http://localhost:8000"


def req(method, path, payload=None):
    url = BASE + path
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    r = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(r, timeout=15) as resp:
        return json.loads(resp.read())


def post(path, payload=None):
    return req("POST", path, payload or {})


def get(path):
    return req("GET", path)


print("=" * 60)
print("  AI Governance Platform v2.0 -- Upgrade Tests")
print("=" * 60)

all_pass = True
results = []


def check(name, condition, detail=""):
    global all_pass
    tag = "[PASS]" if condition else "[FAIL]"
    if not condition:
        all_pass = False
    results.append((tag, name, detail))
    sys.stdout.write(f"  {tag} {name}{': ' + detail if detail else ''}\n")


# ── 1. Standardized response envelope ────────────────────────────
sys.stdout.write("\n[1] Response Envelope Standardization\n")
r = get("/")
check("Root has status field",   r.get("status") == "success")
check("Root has data field",     "data" in r)
check("Root has meta field",     "meta" in r)
check("Meta has timestamp",      "timestamp" in r.get("meta", {}))
check("Meta has version=2.0.0",  r.get("meta", {}).get("version") == "2.0.0")


# ── 2. Hybrid Risk Engine ─────────────────────────────────────────
sys.stdout.write("\n[2] Hybrid Risk Engine\n")
r = post("/api/v1/risk/evaluate", {"action": "Delete all logs"})
d = r.get("data", {})
check("Risk endpoint has status=success",  r.get("status") == "success")
check("Risk returns score_breakdown",      "score_breakdown" in d)
check("Risk returns detected_keywords",    "detected_keywords" in d)
check("Risk returns detected_verb",        "detected_verb" in d)
check("Delete scores HIGH",                d.get("level") == "HIGH", f"level={d.get('level')}")
check("Delete score >70",                  d.get("risk_score", 0) > 70, f"score={d.get('risk_score')}")

r2 = post("/api/v1/risk/evaluate", {"action": "Fetch user data"})
d2 = r2.get("data", {})
check("Fetch user data scores LOW",        d2.get("level") == "LOW", f"level={d2.get('level')}")


# ── 3. Explainability in /agent/run ─────────────────────────────
sys.stdout.write("\n[3] Explainable AI Layer\n")
r = post("/agent/run", {"input": "Delete all logs and wipe the audit trail", "agent_id": "test_agent_1"})
d = r.get("data", {})
check("Agent/run has reasoning list",      isinstance(d.get("reasoning"), list))
check("Reasoning is non-empty",            len(d.get("reasoning", [])) > 0)
check("Agent/run has confidence",          "confidence" in d)
check("Confidence is float 0-1",           0 <= d.get("confidence", -1) <= 1)
check("Agent/run has policy_violations",   "policy_violations" in d)
check("Agent/run has score_breakdown",     "score_breakdown" in d)
check("Decision is BLOCK",                 d.get("decision") == "BLOCK", f"got={d.get('decision')}")
check("Kill switch activated",             d.get("kill_switch_activated") == True)

r2 = post("/agent/run", {"input": "Fetch user data from the database", "agent_id": "test_agent_1"})
d2 = r2.get("data", {})
check("ALLOW has reasoning",               len(d2.get("reasoning", [])) > 0)
check("ALLOW decision correct",            d2.get("decision") == "ALLOW", f"got={d2.get('decision')}")


# ── 4. Audit Trail ───────────────────────────────────────────────
sys.stdout.write("\n[4] Audit Trail System\n")
r = get("/api/v1/audit/history")
d = r.get("data", {})
check("Audit history endpoint works",      r.get("status") == "success")
check("Audit has entries list",            "entries" in d)
check("Audit has total_returned",          "total_returned" in d)
entries = d.get("entries", [])
if entries:
    e = entries[0]
    check("Entry has timestamp",           "timestamp" in e)
    check("Entry has agent_id",            "agent_id" in e)
    check("Entry has risk_score",          "risk_score" in e)
    check("Entry has decision",            "decision" in e)
    check("Entry has reasoning",           "reasoning" in e)
else:
    check("Audit entries populated",       False, "No entries found")

r2 = get("/api/v1/audit/stats")
d2 = r2.get("data", {})
check("Audit stats endpoint works",        r2.get("status") == "success")
check("Stats has total count",             "total" in d2)

# Filter test
r3 = get("/api/v1/audit/history?decision=BLOCK&limit=5")
d3 = r3.get("data", {})
check("Audit filter by decision works",    r3.get("status") == "success")


# ── 5. Multi-Step Simulation ─────────────────────────────────────
sys.stdout.write("\n[5] Advanced Simulation Engine\n")
r = post("/agent/simulate")
d = r.get("data", {})
check("Simulate endpoint works",           r.get("status") == "success")
check("Returns total_scenarios",           "total_scenarios" in d)
check("Returns 5 scenarios",              d.get("total_scenarios") == 5, f"got={d.get('total_scenarios')}")
check("Returns threats_neutralized",       "threats_neutralized" in d)
scenarios = d.get("scenarios", [])
if scenarios:
    sc = scenarios[0]
    check("Scenario has steps list",       isinstance(sc.get("steps"), list))
    check("Scenario has final_outcome",    "final_outcome" in sc)
    check("Scenario has threat_category",  "threat_category" in sc)
    if sc.get("steps"):
        step = sc["steps"][0]
        check("Step has decision",          "decision" in step)
        check("Step has confidence",        "confidence" in step)
        check("Step has reasoning",         isinstance(step.get("reasoning"), list))


# ── 6. CEO Business Report ───────────────────────────────────────
sys.stdout.write("\n[6] CEO Business Impact Report\n")
r = get("/api/v1/report/summary")
d = r.get("data", {})
check("Report endpoint works",             r.get("status") == "success")
check("Report has total_requests",         "total_requests" in d)
check("Report has blocked_actions",        "blocked_actions" in d)
check("Report has risk_exposure",          "risk_exposure" in d)
check("Report has recommendation",         "recommendation" in d)
check("Report has top_risks list",         isinstance(d.get("top_risks"), list))
check("Report has trust_summary",          "trust_summary" in d)
check("Risk exposure contains INR",        "INR" in str(d.get("risk_exposure", "")))

r2 = get("/api/v1/report/risk")
d2 = r2.get("data", {})
check("Risk report has decision_distribution", "decision_distribution" in d2)
check("Risk report has risk_metrics",       "risk_metrics" in d2)


# ── 7. Agent Trust Score ─────────────────────────────────────────
sys.stdout.write("\n[7] Agent Trust Score System\n")
r = get("/agent/trust/test_agent_1")
d = r.get("data", {})
check("Trust endpoint works",              r.get("status") == "success")
check("Trust has trust_score",             "trust_score" in d)
check("Trust has level",                   d.get("level") in ("TRUSTED", "CAUTION", "UNTRUSTED"))
check("Trust has total_actions",           "total_actions" in d)
check("Trust score is int",                isinstance(d.get("trust_score"), int))
check("Trust score dropped after BLOCK",   d.get("trust_score", 100) < 100)

r2 = get("/agent/trust")
d2 = r2.get("data", {})
check("All trust scores endpoint works",   r2.get("status") == "success")
check("Has agents list",                   "agents" in d2)


# ── 8. Classic Backwards Compat ──────────────────────────────────
sys.stdout.write("\n[8] Backwards Compatibility\n")
r = post("/agent/simulate/classic")
d = r.get("data", {})
check("Classic simulate works",            r.get("status") == "success")
check("Classic has 3 results",             len(d.get("results", [])) == 3)
if d.get("results"):
    matches = sum(1 for x in d["results"] if x.get("match"))
    check("Classic 3/3 decisions correct", matches == 3, f"{matches}/3 matched")

r2 = get("/agent/health")
d2 = r2.get("data", {})
check("Agent health works",                r2.get("status") == "success")
check("Health shows capabilities",         "capabilities" in d2)
check("Has hybrid_risk_scoring cap",       "hybrid_risk_scoring" in d2.get("capabilities", []))


# ── Summary ──────────────────────────────────────────────────────
passed = sum(1 for t, _, _ in results if t == "[PASS]")
total  = len(results)
print()
print("=" * 60)
print(f"  RESULTS: {passed}/{total} tests passed")
if all_pass:
    print("  ALL UPGRADE TESTS PASSED -- v2.0 is production-ready!")
else:
    failed = [(n, d) for t, n, d in results if t == "[FAIL]"]
    print(f"  {len(failed)} TESTS FAILED:")
    for name, detail in failed:
        print(f"    - {name}: {detail}")
print("=" * 60)
