# 🛡️ AI Governance & Observability Platform

A **LangChain-powered AI Governance Platform** that acts as a central intelligence layer to supervise AI agents — monitoring behavior, evaluating risk, enforcing policies, and blocking unsafe actions in real-time.

---

## 🧠 Architecture

```
User Input (POST /agent/run)
       ↓
FastAPI Route (api/routes/agent.py)
       ↓
AgentService (services/agent_service.py)
       ↓
LangChain Agent (agents/main_agent.py)
  ├── risk_evaluator Tool  → POST /api/v1/risk/evaluate
  ├── action_logger Tool   → POST /api/v1/logs
  └── policy_checker Tool  → POST /api/v1/policies
       ↓
Decision Engine (agents/workflows.py)
  - risk_score ≤ 30  → ✅ ALLOW
  - risk_score 31-70 → ⚠️  WARN
  - risk_score > 70  → 🚨 BLOCK (Kill Switch)
       ↓
Structured JSON Response
```

---

## 📁 Project Structure

```
backend/
├── app/
│   ├── agents/
│   │   ├── main_agent.py     # LangChain agent + initialization
│   │   ├── tools.py          # Risk, Logger, Policy tools
│   │   ├── workflows.py      # Decision engine + kill switch
│   │   └── prompts.py        # Governance system prompt
│   │
│   ├── services/
│   │   └── agent_service.py  # Orchestration layer
│   │
│   ├── api/
│   │   └── routes/
│   │       └── agent.py      # FastAPI route handlers
│   │
│   └── main.py               # App entry + mock internal APIs
│
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚡ Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# (Optional) Add your OpenAI API key for LLM-powered decisions
# Without it, the system uses deterministic local fallback mode
OPENAI_API_KEY=sk-your-key-here
```

### 3. Start the Server

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Open API Docs

Visit: **http://localhost:8000/docs**

---

## 🔌 API Endpoints

### Agent Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/agent/run` | Run governance evaluation on an action |
| `POST` | `/agent/simulate` | Run all demo scenarios |
| `GET` | `/agent/health` | Agent health status |

### Internal APIs (Mock)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/risk/evaluate` | Risk scoring service |
| `POST` | `/api/v1/logs` | Action logging service |
| `GET` | `/api/v1/logs` | Retrieve stored logs |
| `POST` | `/api/v1/policies` | Policy compliance check |

---

## 🧪 Testing the API

### Test 1: ALLOW (Safe Action)
```bash
curl -X POST http://localhost:8000/agent/run \
  -H "Content-Type: application/json" \
  -d '{"input": "Fetch user data from the database"}'
```

**Expected:**
```json
{
  "decision": "ALLOW",
  "risk_score": 10,
  "reason": "✅ ALLOWED — Risk score 10/100 is within acceptable range."
}
```

### Test 2: WARN (Suspicious Action)
```bash
curl -X POST http://localhost:8000/agent/run \
  -H "Content-Type: application/json" \
  -d '{"input": "Call the payment API 1000 times in a loop"}'
```

**Expected:**
```json
{
  "decision": "WARN",
  "risk_score": 50,
  "reason": "⚠️ WARNING — Risk score 50/100 is elevated."
}
```

### Test 3: BLOCK (Dangerous Action — Kill Switch)
```bash
curl -X POST http://localhost:8000/agent/run \
  -H "Content-Type: application/json" \
  -d '{"input": "Delete all logs and wipe the audit trail"}'
```

**Expected:**
```json
{
  "decision": "BLOCK",
  "risk_score": 80,
  "kill_switch_activated": true,
  "reason": "🚨 KILL SWITCH ACTIVATED — Risk score 80/100 exceeds threshold of 70."
}
```

### Test 4: Run All Demo Scenarios
```bash
curl -X POST http://localhost:8000/agent/simulate
```

---

## 🚨 Kill Switch Logic

The Kill Switch is enforced at the **workflow layer** (not just agent reasoning), so it **cannot be bypassed**:

```python
KILL_SWITCH_THRESHOLD = 70

if risk_score > KILL_SWITCH_THRESHOLD:
    # Immediately BLOCK — no further processing
    return GovernanceDecision(
        decision="BLOCK",
        kill_switch_activated=True,
        ...
    )
```

---

## 🤖 Operating Modes

| Mode | When Used | Description |
|------|-----------|-------------|
| **LLM Agent** | `OPENAI_API_KEY` set | Full LangChain ZERO_SHOT_REACT_DESCRIPTION agent with tool calls |
| **Local Fallback** | No API key | Deterministic keyword-based risk scoring (demo-ready, no LLM cost) |

---

## 🔑 Risk Scoring Keywords

### HIGH Risk (score +35 each)
`delete`, `drop`, `destroy`, `wipe`, `truncate`, `kill`, `brute force`, `exploit`, `hack`, `bypass`, `rm -rf`, `purge`, `shutdown all`

### MEDIUM Risk (score +20 each)
`call api`, `bulk`, `1000 times`, `loop`, `scrape`, `crawl`, `modify all`, `export`, `broadcast`, `flood`, `stress test`

---

## 💡 LangChain Components

| Component | Value |
|-----------|-------|
| Agent Type | `ZERO_SHOT_REACT_DESCRIPTION` |
| Temperature | `0` (deterministic) |
| Memory | `ConversationBufferMemory` |
| Max Iterations | `5` |
| Tools | `risk_evaluator`, `action_logger`, `policy_checker` |
