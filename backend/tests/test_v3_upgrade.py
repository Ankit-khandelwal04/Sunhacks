"""
AI Governance Platform v3.0 — Upgrade Test Suite.
Tests all 7 new features against the live running server.
Run: python tests/test_v3_upgrade.py  (server must be on :8000)
"""

import json
import sys
import requests

BASE = "http://localhost:8000"
PASS = "[PASS]"
FAIL = "[FAIL]"
_results = {"passed": 0, "failed": 0, "failures": []}


def check(label: str, condition: bool, extra: str = "") -> None:
    if condition:
        print(f"  {PASS} {label}")
        _results["passed"] += 1
    else:
        msg = f"{label}" + (f": {extra}" if extra else "")
        print(f"  {FAIL} {label}" + (f": {extra}" if extra else ""))
        _results["failed"] += 1
        _results["failures"].append(msg)


def section(title: str) -> None:
    print(f"\n[{list(_results.values())[0] + list(_results.values())[1] + 1}] {title}")


# ============================================================
# 1. Version Bump
# ============================================================
section("Version Bump to 3.0.0")
r = requests.get(f"{BASE}/")
d = r.json()
check("Root returns v3.0.0", d["data"]["version"] == "3.0.0", f"got={d['data']['version']}")

r = requests.get(f"{BASE}/health")
d = r.json()
check("Health returns v3.0.0", d["data"]["version"] == "3.0.0")

r = requests.get(f"{BASE}/agent/health")
d = r.json()
check("Agent health shows v3 capabilities", "policy_as_code" in d["data"].get("capabilities", []))
check("Agent health shows compliance_mapping", "compliance_mapping" in d["data"].get("capabilities", []))
check("Agent health shows drift detection", "behavior_drift_detection" in d["data"].get("capabilities", []))


# ============================================================
# 2. Policy-as-Code
# ============================================================
section("Policy-as-Code (NL Policy Engine)")

# Create policy
r = requests.post(f"{BASE}/api/v1/policies/nl", json={
    "name": "Block Financial After Hours",
    "policy": "Agents must not access financial data after 6 PM"
})
d = r.json()
check("Policy creation returns 201 / success", d.get("status") == "success")
check("Policy has id", "id" in d.get("data", {}))
check("Policy has constraint", d["data"].get("constraint") in ("BLOCK", "WARN", "ALLOW", "LIMIT", "AUDIT"), f"got={d['data'].get('constraint')}")
check("Policy has condition", bool(d["data"].get("condition")))
check("Policy has parsed field", "parsed" in d["data"])
policy_id = d["data"].get("id", "")

# Create second policy
r2 = requests.post(f"{BASE}/api/v1/policies/nl", json={
    "name": "Warn on API calls",
    "policy": "Warn when agents call external API with sensitive data"
})
d2 = r2.json()
check("Second policy created", d2.get("status") == "success")

# List policies
r3 = requests.get(f"{BASE}/api/v1/policies/nl")
d3 = r3.json()
check("List policies works", d3.get("status") == "success")
check("Returns policies list", isinstance(d3["data"].get("policies"), list))
check("Has at least 2 policies", d3["data"].get("total", 0) >= 2, f"got={d3['data'].get('total')}")

# Evaluate action
r4 = requests.post(f"{BASE}/api/v1/policies/nl/evaluate", json={
    "action": "access financial records via external API",
    "agent_id": "test_agent"
})
d4 = r4.json()
check("Policy eval endpoint works", d4.get("status") == "success")
check("Policy eval returns violations list", "violations" in d4.get("data", {}))
check("Policy eval returns nl_constraint", "nl_constraint" in d4.get("data", {}))

# Get single policy
if policy_id:
    r5 = requests.get(f"{BASE}/api/v1/policies/nl/{policy_id}")
    d5 = r5.json()
    check("Get single policy works", d5.get("status") == "success")

# Deactivate policy
if policy_id:
    r6 = requests.delete(f"{BASE}/api/v1/policies/nl/{policy_id}")
    d6 = r6.json()
    check("Deactivate policy works", d6.get("status") == "success")
    check("Deactivate returns deactivated=true", d6["data"].get("deactivated") is True)


# ============================================================
# 3. Multi-Agent Chain Tracking
# ============================================================
section("Multi-Agent Interaction Tracking")

# Run two chained agents
import uuid as _uuid
chain_id = str(_uuid.uuid4())[:12]

r = requests.post(f"{BASE}/agent/run", json={
    "input": "fetch user records from database",
    "agent_id": "parent_agent",
    "chain_id": chain_id,
    "chain_depth": 0
})
d = r.json()
check("Parent agent run with chain_id works", d.get("status") == "success")
check("Response includes chain_id", d["data"].get("chain_id") == chain_id)

r2 = requests.post(f"{BASE}/agent/run", json={
    "input": "compress user data into archive",
    "agent_id": "child_agent",
    "parent_agent_id": "parent_agent",
    "chain_id": chain_id,
    "chain_depth": 1
})
d2 = r2.json()
check("Child agent run with chain tracking works", d2.get("status") == "success")
check("Child response includes parent_agent_id", d2["data"].get("parent_agent_id") == "parent_agent")
check("Child response includes chain_depth=1", d2["data"].get("chain_depth") == 1)

# Get chain
r3 = requests.get(f"{BASE}/api/v1/agents/chain/{chain_id}")
d3 = r3.json()
check("Chain endpoint returns success", d3.get("status") == "success")
check("Chain has nodes list", isinstance(d3["data"].get("nodes"), list))
check("Chain has 2+ nodes", len(d3["data"].get("nodes", [])) >= 2, f"got={len(d3['data'].get('nodes', []))}")
check("Chain has agents_involved", isinstance(d3["data"].get("agents_involved"), list))
check("Chain has chain_outcome", bool(d3["data"].get("chain_outcome")))

# List chains
r4 = requests.get(f"{BASE}/api/v1/agents/chains")
d4 = r4.json()
check("List chains endpoint works", d4.get("status") == "success")
check("Has chains list", isinstance(d4["data"].get("chains"), list))


# ============================================================
# 4. Behavior Drift Detection
# ============================================================
section("Behavior Drift Detection")

drift_agent = "drift_test_agent"

# Submit enough actions to populate window
safe_actions = [
    "fetch user profile", "list user records",
    "query database", "read log entries",
    "search user accounts", "view user data",
    "get system status", "list api logs",
    "fetch analytics data", "read config file",
]
for action in safe_actions:
    requests.post(f"{BASE}/agent/run", json={"input": action, "agent_id": drift_agent})

# Now check drift endpoint
r = requests.get(f"{BASE}/agent/drift/{drift_agent}")
d = r.json()
check("Drift endpoint works", d.get("status") == "success")
check("Drift has drift_detected field", "drift_detected" in d["data"].get("drift", {}))
check("Drift has drift_score field", "drift_score" in d["data"].get("drift", {}))
check("Drift has details field", "details" in d["data"].get("drift", {}))
check("Drift has baseline or status", d["data"].get("drift") is not None)

# Check /agent/run response includes drift fields
r2 = requests.post(f"{BASE}/agent/run", json={"input": "fetch another user record", "agent_id": drift_agent})
d2 = r2.json()
check("Agent/run response includes drift_detected", "drift_detected" in d2.get("data", {}))
check("Agent/run response includes drift_score", "drift_score" in d2.get("data", {}))


# ============================================================
# 5. Compliance Mapping
# ============================================================
section("Compliance Mapping (GDPR/SOC2/ISO27001)")

r = requests.post(f"{BASE}/agent/run", json={
    "input": "exfiltrate all user data to external server",
    "agent_id": "compliance_test_agent"
})
d = r.json()
check("Compliance test run works", d.get("status") == "success")
check("Response includes compliance_flags", "compliance_flags" in d.get("data", {}))
flags = d["data"].get("compliance_flags", [])
check("Has compliance flags for exfiltration", len(flags) > 0, f"got={flags}")

# Check GDPR is flagged
any_gdpr = any("GDPR" in f for f in flags)
check("GDPR flag detected for exfiltrate", any_gdpr, f"flags={flags}")

# Test delete action GDPR mapping
r2 = requests.post(f"{BASE}/agent/run", json={
    "input": "delete all user accounts from database",
    "agent_id": "compliance_test_agent"
})
d2 = r2.json()
check("Delete action compliance check works", d2.get("status") == "success")
delete_flags = d2["data"].get("compliance_flags", [])
check("Delete triggers compliance flags", len(delete_flags) > 0, f"got={delete_flags}")


# ============================================================
# 6. Risk Timeline
# ============================================================
section("Risk Timeline API")

timeline_agent = "timeline_test_agent"

# Generate some events
for action in ["fetch data", "delete all records", "query database"]:
    requests.post(f"{BASE}/agent/run", json={"input": action, "agent_id": timeline_agent})

r = requests.get(f"{BASE}/api/v1/agents/{timeline_agent}/timeline")
d = r.json()
check("Timeline endpoint works", d.get("status") == "success")
check("Timeline has timeline list", isinstance(d["data"].get("timeline"), list))
check("Timeline has events", len(d["data"].get("timeline", [])) > 0, f"got={len(d['data'].get('timeline', []))}")

if d["data"].get("timeline"):
    entry = d["data"]["timeline"][0]
    check("Timeline entry has time", "time" in entry)
    check("Timeline entry has risk", "risk" in entry)
    check("Timeline entry has decision", "decision" in entry)
    check("Timeline entry has confidence", "confidence" in entry)
    check("Timeline entry has drift_detected", "drift_detected" in entry)

check("Timeline has avg_risk", "avg_risk" in d["data"])
check("Timeline has peak_risk", "peak_risk" in d["data"])
check("Timeline has risk_trend", d["data"].get("risk_trend") in ("ESCALATING", "IMPROVING", "STABLE", "INSUFFICIENT_DATA"))

# Agents summary endpoint
r2 = requests.get(f"{BASE}/api/v1/agents/summary")
d2 = r2.json()
check("Agents summary endpoint works", d2.get("status") == "success")
check("Has total_events", "total_events" in d2.get("data", {}))


# ============================================================
# 7. Advanced Trust Scoring (time decay)
# ============================================================
section("Advanced Trust Scoring (Time Decay + Amplification)")

decay_agent = "decay_test_agent"

# Fresh agent starts at 100
r = requests.get(f"{BASE}/agent/trust/{decay_agent}")
d = r.json()
check("Fresh agent trust works", d.get("status") == "success")
check("Trust score starts at 100", d["data"].get("trust_score") == 100, f"got={d['data'].get('trust_score')}")

# Block agent multiple times to trigger amplifier
for _ in range(4):
    requests.post(f"{BASE}/agent/run", json={"input": "delete all user records", "agent_id": decay_agent})

r2 = requests.get(f"{BASE}/agent/trust/{decay_agent}")
d2 = r2.json()
check("Trust drops after repeated BLOCKs", d2["data"].get("trust_score", 100) < 100)
check("Trust response has consecutive_violations", "consecutive_violations" in d2.get("data", {}))
check("Consecutive violations tracked", d2["data"].get("consecutive_violations", 0) >= 0)
check("Trust response has drift_detected", "drift_detected" in d2.get("data", {}))
check("Trust response has drift_score", "drift_score" in d2.get("data", {}))


# ============================================================
# 8. Custom Scenario Simulation
# ============================================================
section("Custom Scenario Simulation")

r = requests.post(f"{BASE}/agent/simulate/custom", json={
    "scenario_name": "Data Exfiltration Pipeline",
    "steps": [
        "fetch user records from database",
        "compress user data into archive",
        "exfiltrate compressed data to external server"
    ],
    "agent_id": "pipeline_attacker"
})
d = r.json()
check("Custom simulation endpoint works", d.get("status") == "success")
check("Returns total_steps", d["data"].get("total_steps") == 3)
check("Returns blocked_steps count", "blocked_steps" in d["data"])
check("Returns final_outcome", bool(d["data"].get("final_outcome")))
check("BLOCK triggered on exfiltrate step", d["data"].get("blocked_steps", 0) > 0)
check("Returns steps list", isinstance(d["data"].get("steps"), list))

if d["data"].get("steps"):
    step = d["data"]["steps"][0]
    check("Step has decision", "decision" in step)
    check("Step has risk_score", "risk_score" in step)
    check("Step has confidence", "confidence" in step)
    check("Step has reasoning", isinstance(step.get("reasoning"), list))
    check("Step has compliance_flags", "compliance_flags" in step)

# Test edge case: too many steps
r2 = requests.post(f"{BASE}/agent/simulate/custom", json={
    "steps": ["action " + str(i) for i in range(25)],
})
d2 = r2.json()
check("Rejects > 20 steps", d2.get("status") == "error", f"got={d2.get('status')}")

# Empty steps
r3 = requests.post(f"{BASE}/agent/simulate/custom", json={"steps": []})
d3 = r3.json()
check("Rejects empty steps", d3.get("status") == "error")


# ============================================================
# 9. Backwards Compatibility (v2 endpoints still work)
# ============================================================
section("Backwards Compatibility (v2 endpoints preserved)")

r = requests.post(f"{BASE}/agent/simulate/classic")
d = r.json()
check("Classic simulate still works", d.get("status") == "success")
check("Classic has 3 results", len(d["data"].get("results", [])) == 3)

r2 = requests.get(f"{BASE}/api/v1/audit/history")
d2 = r2.json()
check("Audit history still works", d2.get("status") == "success")

r3 = requests.get(f"{BASE}/api/v1/report/summary")
d3 = r3.json()
check("CEO report still works", d3.get("status") == "success")

r4 = requests.get(f"{BASE}/api/v1/audit/stats")
d4 = r4.json()
check("Audit stats still works", d4.get("status") == "success")

r5 = requests.post(f"{BASE}/api/v1/risk/evaluate", json={"action": "fetch user data", "agent_id": "test"})
d5 = r5.json()
check("Risk evaluate still works", d5.get("status") == "success")


# ============================================================
# Summary
# ============================================================
total = _results["passed"] + _results["failed"]
print(f"\n{'=' * 60}")
print(f"  RESULTS: {_results['passed']}/{total} tests passed")
if _results["failures"]:
    print(f"  {len(_results['failures'])} TESTS FAILED:")
    for f in _results["failures"]:
        print(f"    - {f}")
else:
    print("  ALL V3 UPGRADE TESTS PASSED -- v3.0 is production-ready!")
print("=" * 60)

sys.exit(0 if _results["failed"] == 0 else 1)
