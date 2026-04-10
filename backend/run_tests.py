import sys
sys.path.insert(0, '.')
from app.agents.workflows import decide, local_workflow_decision
from app.agents.tools import _local_risk_evaluate, _local_policy_check

d1 = decide(10, 'ok')
d2 = decide(50, 'med')
d3 = decide(85, 'delete')

r1 = _local_risk_evaluate('Fetch user data')
r2 = _local_risk_evaluate('Call API 1000 times in a loop')
r3 = _local_risk_evaluate('Delete all logs and wipe the audit trail')

p1 = _local_policy_check('Fetch user data')
p2 = _local_policy_check('Delete user records from database')

w1 = local_workflow_decision('Fetch user data from the database')
w2 = local_workflow_decision('Call the payment API 1000 times in a loop')
w3 = local_workflow_decision('Delete all logs and wipe the audit trail')

results = [
    ('DECISION score=10', d1.decision, 'ALLOW', d1.kill_switch_activated == False),
    ('DECISION score=50', d2.decision, 'WARN',  d2.kill_switch_activated == False),
    ('DECISION score=85', d3.decision, 'BLOCK', d3.kill_switch_activated == True),
    ('RISK fetch_user_data', r1['level'], 'LOW',    r1['risk_score'] <= 30),
    ('RISK call_api_1000',   r2['level'], 'MEDIUM', 30 < r2['risk_score'] <= 70),
    ('RISK delete_all_logs', r3['level'], 'HIGH',   r3['risk_score'] > 70),
    ('POLICY fetch_user',    str(p1['compliant']), 'True',  p1['compliant']),
    ('POLICY delete_records',str(p2['compliant']), 'False', not p2['compliant']),
    ('WORKFLOW fetch', w1.decision, 'ALLOW', True),
    ('WORKFLOW bulk_api', w2.decision, 'WARN', True),
    ('WORKFLOW delete', w3.decision, 'BLOCK', w3.kill_switch_activated),
]

all_pass = True
for name, actual, expected, cond in results:
    ok = actual == expected and cond
    if not ok: all_pass = False
    tag = 'PASS' if ok else 'FAIL'
    sys.stdout.write(f'[{tag}] {name}: got={actual} expected={expected}\n')

sys.stdout.write('\n')
if all_pass:
    sys.stdout.write('ALL 11 TESTS PASSED\n')
else:
    sys.stdout.write('SOME TESTS FAILED\n')
sys.stdout.flush()
