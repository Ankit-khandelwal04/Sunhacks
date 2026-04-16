# 🛡️ AI Governance & Observability Platform v4.1

A **LangChain-powered AI Governance Platform** that acts as a central intelligence layer to supervise AI agents — monitoring behavior, evaluating risk, enforcing policies, and blocking unsafe actions in real-time.

**v4.1 Features:**
- 🔍 **LLM Observability**: Comprehensive logging of all LLM interactions with performance metrics
- 🧠 **RAG Policy Intelligence**: Semantic policy retrieval using embeddings for context-aware decisions
- 🔒 **Security Hardening**: PII redaction, rate limiting, and input sanitization
- 📝 **Robust JSON Parsing**: Multi-strategy parser with fallback mechanisms
- 🌐 **Complete Offline Operation**: 100% offline with local Ollama LLM (no external API dependencies)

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

# Configure Ollama settings (required)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Enable v4.1 features
OLLAMA_ENABLE_RAG=True
OLLAMA_ENABLE_PII_REDACTION=True
OLLAMA_RATE_LIMIT=100
```

### 3. Install and Start Ollama

```bash
# Install Ollama (see https://ollama.ai)
# On macOS/Linux:
curl https://ollama.ai/install.sh | sh

# On Windows: Download from https://ollama.ai/download

# Pull the required models
ollama pull phi3:mini
ollama pull nomic-embed-text

# Verify Ollama is running
curl http://localhost:11434/api/tags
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

### v4.1 LLM Observability Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/llm/logs` | Query LLM interaction logs with filtering |
| `GET` | `/api/v1/llm/metrics` | Aggregated LLM statistics and performance metrics |
| `GET` | `/api/v1/llm/models` | List available Ollama models |
| `POST` | `/api/v1/llm/circuit/reset` | Manually reset circuit breaker (admin) |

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
| **LLM Agent** | Ollama available | Full LangChain agent with Ollama phi3:mini model |
| **Local Fallback** | Ollama unavailable | Deterministic keyword-based risk scoring (circuit breaker OPEN) |

**Note:** The system automatically falls back to local mode when:
- Ollama server is unreachable
- Circuit breaker is OPEN (after 3 consecutive failures)
- LLM call times out (>30 seconds)
- JSON parsing fails on all strategies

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
| LLM Provider | Ollama (phi3:mini) |
| Temperature | `0` (deterministic) |
| Memory | `ConversationBufferMemory` |
| Max Iterations | `5` |
| Tools | `risk_evaluator`, `action_logger`, `policy_checker` |

---

## 🆕 v4.1 Features

### 1. LLM Observability
- Comprehensive logging of all LLM interactions to database
- Performance metrics: response time, token usage, cache hit rate
- Error tracking with retry counts and circuit breaker state
- Query interface with filtering by agent, time range, success status

### 2. RAG Policy Intelligence
- Semantic policy retrieval using nomic-embed-text embeddings
- Top-k similarity search with cosine similarity (threshold: 0.5)
- Automatic policy injection into LLM prompts for context-aware decisions
- Result caching with 5-minute TTL for performance

### 3. Security Hardening
- **PII Redaction**: Automatic detection and redaction of emails, phones, credit cards, SSNs
- **Rate Limiting**: Sliding window algorithm (100 requests/60 seconds per agent)
- **Input Sanitization**: SQL/command injection detection with risk penalties

### 4. Robust JSON Parsing
- 4-strategy fallback parser:
  1. Direct json.loads()
  2. Markdown code block extraction
  3. Regex-based JSON extraction
  4. Common error fixing (quotes, commas, escapes)
- Automatic fallback to local mode if all strategies fail

### 5. Complete Offline Operation
- Zero external API dependencies
- All processing done with local Ollama instance
- Graceful degradation when Ollama unavailable
- Circuit breaker pattern prevents cascading failures

---

## 📊 System Status

Check system health and Ollama status:

```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "4.1.0",
  "llm_mode": "llm_agent",
  "ollama_available": true,
  "ollama_model": "phi3:mini",
  "circuit_breaker_state": "CLOSED"
}
```

---

## 🔍 LLM Observability Examples

### Query LLM Logs
```bash
curl "http://localhost:8000/api/v1/llm/logs?agent_id=governance_agent&limit=10"
```

### Get LLM Metrics
```bash
curl "http://localhost:8000/api/v1/llm/metrics?agent_id=governance_agent"
```

**Response:**
```json
{
  "total_calls": 150,
  "success_rate": 98.67,
  "average_response_time": 245,
  "p95_response_time": 450,
  "cache_hit_rate": 35.33,
  "fallback_rate": 1.33,
  "circuit_breaker_state": "CLOSED"
}
```

### List Available Models
```bash
curl http://localhost:8000/api/v1/llm/models
```

### Reset Circuit Breaker (Admin)
```bash
curl -X POST http://localhost:8000/api/v1/llm/circuit/reset \
  -H "Content-Type: application/json" \
  -d '{"reason": "Verified Ollama is healthy after maintenance"}'
```
