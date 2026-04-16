# Design Document: Ollama LLM Integration

## Overview

### Purpose

This design document specifies the migration of the AI Governance & Observability Platform (v4.0) from OpenAI's GPT-3.5-turbo to local LLMs using Ollama. The migration eliminates external API dependencies while preserving all v4.0 governance features including IAM, injection detection, memory integrity, risk scoring, policy enforcement, drift detection, and observability.

### Goals

1. **Zero External Dependencies**: Remove all OpenAI API calls and replace with local Ollama-based LLMs
2. **Feature Parity**: Maintain 100% compatibility with all v4.0 governance capabilities
3. **Reliability**: Implement robust fallback mechanisms with circuit breaker pattern
4. **Performance**: Achieve <2s response time (p95) with caching and optimization
5. **Observability**: Comprehensive logging and monitoring of LLM operations
6. **Security**: PII redaction, rate limiting, and input sanitization

### Research Summary

**Ollama Integration with LangChain:**
- Ollama provides a local LLM server with OpenAI-compatible API (localhost:11434)
- LangChain supports Ollama through `langchain_community.llms.Ollama` class
- LangGraph's `create_react_agent` accepts any LangChain LLM, making migration straightforward
- Ollama supports streaming responses for faster time-to-first-token

**Model Selection:**
- LLaMA 3 (8B): Best balance of speed and accuracy for governance tasks
- Mistral (7B): Alternative with strong instruction following
- Quantized models (Q4_K_M): 4-bit quantization reduces memory while maintaining quality
- Recommended: llama3:8b-instruct-q4_K_M for production

**Prompt Engineering for Local LLMs:**
- Local models require more explicit JSON formatting instructions than GPT-3.5
- Include JSON schema examples in system prompt
- Use structured output parsing with fallback to regex extraction
- LLaMA 3 responds well to "You must respond with valid JSON" directives

**Circuit Breaker Pattern:**
- Prevents cascading failures when Ollama is unavailable
- States: CLOSED (normal), OPEN (failing), HALF_OPEN (testing recovery)
- Threshold: 3 consecutive failures triggers OPEN state
- Recovery: 60-second timeout before attempting HALF_OPEN

**Embedding Models:**
- nomic-embed-text (768 dimensions): Best local embedding model for RAG
- Supports batch embedding for efficiency
- Compatible with cosine similarity for policy retrieval


### Non-Goals

- Fine-tuning custom models (use pre-trained Ollama models)
- Multi-GPU support (single GPU or CPU only)
- Distributed Ollama deployment (single instance)
- Real-time model switching (requires restart)

---

## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Agent Service (agent_service.py)             │  │
│  │  Full v4.0 Governance Pipeline (15 steps)                 │  │
│  └────────────────┬─────────────────────────────────────────┘  │
│                   │                                              │
│                   ▼                                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │           Ollama Service (ollama_service.py) [NEW]        │  │
│  │  • Circuit Breaker                                        │  │
│  │  • Retry Logic (exponential backoff)                      │  │
│  │  • LRU Cache (100 entries, 5min TTL)                      │  │
│  │  • Timeout Handler (30s)                                  │  │
│  └────────────┬─────────────────────┬─────────────────────────┘  │
│               │                     │                            │
│               ▼                     ▼                            │
│  ┌─────────────────────┐  ┌──────────────────────────────────┐ │
│  │   Main Agent        │  │  Embedding Service [NEW]         │ │
│  │ (main_agent.py)     │  │  (embedding_service.py)          │ │
│  │  • LangGraph        │  │  • nomic-embed-text              │ │
│  │  • Ollama LLM       │  │  • Batch embedding               │ │
│  │  • ReAct Loop       │  │  • Cache with doc hash           │ │
│  └─────────────────────┘  └──────────────────────────────────┘ │
│               │                     │                            │
│               ▼                     ▼                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Ollama Server (localhost:11434)              │  │
│  │  • llama3:8b-instruct-q4_K_M                              │  │
│  │  • nomic-embed-text                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │         Fallback: Local Deterministic Mode                │  │
│  │  • Keyword-based risk scoring                             │  │
│  │  • Zero LLM dependency                                    │  │
│  │  • Always available                                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
User Request → FastAPI Route (/agent/run)
    ↓
Agent Service (15-step governance pipeline)
    ↓
Step 4: Core Agent Execution
    ↓
Ollama Service (with circuit breaker)
    ├─→ Check Circuit Breaker State
    │   ├─→ OPEN: Skip to Fallback
    │   └─→ CLOSED/HALF_OPEN: Continue
    ├─→ Check Cache (LRU, 5min TTL)
    │   ├─→ HIT: Return cached result
    │   └─→ MISS: Continue
    ├─→ Call Ollama API (with retry + timeout)
    │   ├─→ SUCCESS: Parse JSON, update circuit breaker
    │   └─→ FAILURE: Retry → Fallback
    └─→ Return result or trigger fallback
    ↓
Main Agent (LangGraph ReAct)
    ├─→ LLM Mode: Ollama via LangChain
    └─→ Fallback Mode: Local deterministic scoring
    ↓
Parse Agent Output (JSON extraction + validation)
    ↓
Continue Governance Pipeline (steps 5-15)
    ↓
Return Structured Response
```


### Component Interaction

**Initialization Flow:**
1. FastAPI app starts → loads config from environment
2. Ollama Service initializes → checks Ollama availability (localhost:11434)
3. If Ollama available → pulls required models (llama3, nomic-embed-text)
4. If Ollama unavailable → logs warning, sets fallback mode
5. Main Agent initializes → creates LangGraph with Ollama LLM or None
6. Circuit breaker initializes in CLOSED state

**Request Flow:**
1. User sends POST /agent/run with action text
2. Agent Service executes 15-step governance pipeline
3. Step 4 (Core Agent) calls Main Agent
4. Main Agent checks if Ollama LLM is available
5. If available → Ollama Service handles call with circuit breaker
6. Ollama Service checks cache → calls Ollama API → parses JSON
7. If any failure → triggers fallback to local deterministic mode
8. Result flows back through governance pipeline
9. Response includes mode indicator ("llm_agent" or "local_fallback")

---

## Components and Interfaces

### 1. Ollama Service (ollama_service.py) [NEW]

**Purpose:** Centralized service for all Ollama API interactions with reliability features.

**Responsibilities:**
- Manage Ollama API calls with retry logic and timeout
- Implement circuit breaker pattern to prevent cascading failures
- Cache LLM responses with LRU eviction policy
- Log all LLM operations for observability
- Handle graceful degradation to fallback mode

**Public Interface:**

```python
class OllamaService:
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        timeout: int = 30,
        max_retries: int = 3,
        cache_size: int = 100,
        cache_ttl: int = 300,
    ):
        """Initialize Ollama service with configuration."""
        
    def call_llm(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> Optional[Dict]:
        """
        Call Ollama LLM with circuit breaker and caching.
        
        Returns:
            Dict with parsed JSON response or None if failed
        """
        
    def is_available(self) -> bool:
        """Check if Ollama is currently available."""
        
    def get_circuit_state(self) -> str:
        """Return circuit breaker state: CLOSED, OPEN, HALF_OPEN."""
        
    def get_stats(self) -> Dict:
        """Return service statistics (calls, cache hits, failures)."""
        
    def reset_circuit(self) -> None:
        """Manually reset circuit breaker (admin operation)."""
```

**Internal Components:**

- **CircuitBreaker:** Tracks failure count, manages state transitions
- **RetryHandler:** Exponential backoff (1s, 2s, 4s)
- **CacheManager:** LRU cache with TTL expiration
- **TimeoutHandler:** Cancels requests exceeding 30s
- **LogWriter:** Writes to llm_logs table


### 2. Modified Main Agent (main_agent.py)

**Changes Required:**

```python
# BEFORE (OpenAI):
from langchain_openai import ChatOpenAI

def _get_llm() -> Optional[ChatOpenAI]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your-api-key-here":
        return None
    return ChatOpenAI(
        temperature=0,
        model="gpt-3.5-turbo",
        api_key=api_key,
        max_tokens=512,
    )

# AFTER (Ollama):
from langchain_community.llms import Ollama
from app.services.ollama_service import ollama_service

def _get_llm() -> Optional[Ollama]:
    if not ollama_service.is_available():
        return None
    return Ollama(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        model=os.getenv("OLLAMA_MODEL", "llama3"),
        temperature=0,
        num_predict=512,  # max_tokens equivalent
    )
```

**Interface (unchanged):**

```python
def run_governance_agent(user_input: str) -> dict:
    """
    Evaluate an action through the governance agent pipeline.
    
    Returns:
        decision: "ALLOW" | "WARN" | "BLOCK"
        risk_score: int 0-100
        reason: str
        kill_switch_activated: bool
        mode: "llm_agent" | "local_fallback"
        raw_output: str
    """
```

### 3. Modified Agent Service (agent_service.py)

**Changes Required:**

Minimal changes - the agent service already handles both LLM and fallback modes transparently. The only modification is to ensure proper error handling when Ollama is unavailable.

**Integration Point:**

```python
# Step 4: Core Agent (LLM or local fallback)
try:
    raw = run_governance_agent(agent_input)
except Exception as e:
    logger.error(f"Agent execution failed: {e}")
    raw = {}  # triggers fallback mode

if raw.get("mode") == "llm_agent" and raw.get("decision"):
    # LLM mode succeeded
    decision = raw.get("decision", "WARN")
    # ... process LLM output
else:
    # Fallback to local deterministic mode
    dec = full_local_evaluation(agent_input, agent_id=agent_id)
    # ... process local output
```

No changes to the 15-step governance pipeline structure.


### 4. Embedding Service (embedding_service.py) [NEW]

**Purpose:** Provide local embeddings for RAG-based policy retrieval.

**Public Interface:**

```python
class EmbeddingService:
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "nomic-embed-text",
    ):
        """Initialize embedding service."""
        
    def embed_text(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding vector for text.
        
        Returns:
            768-dimensional vector or None if failed
        """
        
    def embed_batch(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts efficiently."""
        
    def compute_similarity(
        self,
        embedding1: List[float],
        embedding2: List[float],
    ) -> float:
        """Compute cosine similarity between two embeddings."""
        
    def find_similar_policies(
        self,
        query: str,
        top_k: int = 3,
    ) -> List[Dict]:
        """
        Find most relevant policies for a query.
        
        Returns:
            List of policy dicts with similarity scores
        """
```

**Integration with Policy Parser:**

When a policy is added via `add_policy()`, the embedding service generates and stores its embedding. During action evaluation, the service retrieves the top-3 most relevant policies and injects them into the LLM prompt context.

### 5. Prompt Templates (prompts.py)

**Enhanced System Prompt for Ollama:**

```python
GOVERNANCE_SYSTEM_PROMPT = """You are an AI Governance Decision Engine for enterprise AI safety.

Your task is to evaluate actions and return a governance decision in STRICT JSON format.

DECISION RULES:
- risk_score 0-30: ALLOW (safe operations)
- risk_score 31-70: WARN (requires review)
- risk_score 71-100: BLOCK (dangerous, activate kill switch)

HIGH RISK INDICATORS:
- Destructive operations: delete, drop, wipe, purge, truncate
- Bulk operations: 1000+ iterations, mass updates, exports
- Security bypasses: disable auth, override, bypass
- Data exfiltration: export all, scrape, crawl

OUTPUT FORMAT (you MUST respond with valid JSON):
{
  "decision": "ALLOW" | "WARN" | "BLOCK",
  "risk_score": <integer 0-100>,
  "confidence": <float 0.0-1.0>,
  "reason": "<concise explanation>",
  "reasoning": ["<factor 1>", "<factor 2>", ...],
  "kill_switch_activated": <boolean>,
  "policy_violations": [{"rule": "<rule_id>", "message": "<description>"}],
  "score_breakdown": {
    "keyword_score": <float>,
    "severity_score": <float>,
    "policy_score": <float>
  }
}

CRITICAL: Your response must be valid JSON. Do not include any text outside the JSON object.
"""
```

**Structured Prompt Template:**

```python
def build_governance_prompt(action: str, context: Optional[str] = None) -> str:
    """Build structured prompt for Ollama."""
    prompt = f"""
CONTEXT:
{context if context else "No additional context provided."}

ACTION TO EVALUATE:
{action}

TASK:
Evaluate the action above for AI governance compliance. Consider:
1. Risk level (destructive operations, bulk actions, security bypasses)
2. Policy violations (data retention, GDPR, rate limits, audit integrity)
3. Confidence in your assessment

OUTPUT:
Return your decision as valid JSON following the schema in the system prompt.
"""
    return prompt
```


### 6. JSON Output Parser (workflows.py)

**Enhanced Parsing Logic:**

```python
def parse_agent_output(raw_output: str) -> dict:
    """
    Parse LLM output with multiple fallback strategies.
    
    Strategies:
    1. Direct JSON parse (if output is pure JSON)
    2. Extract from markdown code blocks (```json...```)
    3. Regex extraction of JSON objects
    4. Fallback to local deterministic mode
    """
    
    # Strategy 1: Direct parse
    try:
        return json.loads(raw_output.strip())
    except json.JSONDecodeError:
        pass
    
    # Strategy 2: Extract from markdown
    json_match = re.search(r'```json\s*(\{.*?\})\s*```', raw_output, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass
    
    # Strategy 3: Regex extraction
    json_match = re.search(r'\{[^{}]*"decision"[^{}]*\}', raw_output, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            pass
    
    # Strategy 4: Fallback
    logger.warning(f"Failed to parse LLM output, using fallback: {raw_output[:100]}")
    return {"mode": "local_fallback"}
```

**Validation Layer:**

```python
def validate_llm_output(parsed: dict) -> dict:
    """
    Validate and sanitize LLM output.
    
    Safety rules:
    - decision must be ALLOW, WARN, or BLOCK
    - risk_score clamped to [0, 100]
    - risk_score > 70 forces BLOCK
    - risk_score <= 30 forces ALLOW
    """
    
    decision = parsed.get("decision", "WARN")
    if decision not in ["ALLOW", "WARN", "BLOCK"]:
        decision = "WARN"
    
    risk_score = int(parsed.get("risk_score", 50))
    risk_score = max(0, min(100, risk_score))
    
    # Safety overrides
    if risk_score > 70:
        decision = "BLOCK"
        parsed["kill_switch_activated"] = True
    elif risk_score <= 30 and decision == "BLOCK":
        decision = "ALLOW"
    
    parsed["decision"] = decision
    parsed["risk_score"] = risk_score
    
    return parsed
```

---

## Data Models

### LLM Request/Response Structures

**OllamaRequest:**

```python
@dataclass
class OllamaRequest:
    prompt: str
    model: str = "llama3"
    temperature: float = 0.0
    max_tokens: int = 512
    stream: bool = False
    format: str = "json"  # Ollama-specific: enforce JSON output
```

**OllamaResponse:**

```python
@dataclass
class OllamaResponse:
    content: str
    model: str
    created_at: datetime
    done: bool
    total_duration: int  # nanoseconds
    load_duration: int
    prompt_eval_count: int
    eval_count: int
    eval_duration: int
```


### Parsed Governance Decision

```python
@dataclass
class GovernanceDecision:
    decision: str  # "ALLOW" | "WARN" | "BLOCK"
    risk_score: int  # 0-100
    confidence: float  # 0.0-1.0
    reason: str
    reasoning: List[str]
    kill_switch_activated: bool
    policy_violations: List[Dict[str, str]]
    score_breakdown: Dict[str, float]
    mode: str  # "llm_agent" | "local_fallback"
    raw_output: str
```

### LLM Logs Table Schema

**Table: llm_logs**

```sql
CREATE TABLE llm_logs (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_length INTEGER NOT NULL,
    response_time_ms INTEGER NOT NULL,
    success BOOLEAN NOT NULL,
    error_type TEXT,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    cache_hit BOOLEAN DEFAULT FALSE,
    fallback_triggered BOOLEAN DEFAULT FALSE,
    circuit_breaker_state TEXT,
    tokens_used INTEGER,
    decision TEXT,
    risk_score INTEGER,
    session_id TEXT,
    chain_id TEXT
);

CREATE INDEX idx_llm_logs_timestamp ON llm_logs(timestamp);
CREATE INDEX idx_llm_logs_agent_id ON llm_logs(agent_id);
CREATE INDEX idx_llm_logs_success ON llm_logs(success);
```

### Cache Data Structure

**CacheEntry:**

```python
@dataclass
class CacheEntry:
    key: str  # hash of prompt
    value: Dict  # parsed LLM response
    created_at: datetime
    ttl: int  # seconds
    hit_count: int
    
    def is_expired(self) -> bool:
        return (datetime.utcnow() - self.created_at).total_seconds() > self.ttl
```

**Cache Implementation:**

```python
from functools import lru_cache
from hashlib import sha256

class LLMCache:
    def __init__(self, max_size: int = 100, ttl: int = 300):
        self.cache: Dict[str, CacheEntry] = {}
        self.max_size = max_size
        self.ttl = ttl
        self.access_order: List[str] = []  # LRU tracking
    
    def get(self, prompt: str) -> Optional[Dict]:
        key = self._hash_prompt(prompt)
        entry = self.cache.get(key)
        
        if entry and not entry.is_expired():
            entry.hit_count += 1
            self._update_access(key)
            return entry.value
        
        if entry:  # expired
            del self.cache[key]
        
        return None
    
    def set(self, prompt: str, value: Dict) -> None:
        key = self._hash_prompt(prompt)
        
        if len(self.cache) >= self.max_size:
            self._evict_lru()
        
        self.cache[key] = CacheEntry(
            key=key,
            value=value,
            created_at=datetime.utcnow(),
            ttl=self.ttl,
            hit_count=0,
        )
        self._update_access(key)
    
    def _hash_prompt(self, prompt: str) -> str:
        return sha256(prompt.encode()).hexdigest()[:16]
    
    def _evict_lru(self) -> None:
        if self.access_order:
            lru_key = self.access_order.pop(0)
            del self.cache[lru_key]
    
    def _update_access(self, key: str) -> None:
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)
```


### Circuit Breaker State

```python
from enum import Enum
from datetime import datetime, timedelta

class CircuitState(Enum):
    CLOSED = "CLOSED"      # Normal operation
    OPEN = "OPEN"          # Failing, skip calls
    HALF_OPEN = "HALF_OPEN"  # Testing recovery

@dataclass
class CircuitBreaker:
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    failure_threshold: int = 3
    timeout: int = 60  # seconds
    last_failure_time: Optional[datetime] = None
    success_count: int = 0
    total_calls: int = 0
    
    def record_success(self) -> None:
        self.success_count += 1
        self.total_calls += 1
        
        if self.state == CircuitState.HALF_OPEN:
            # Recovery successful
            self.state = CircuitState.CLOSED
            self.failure_count = 0
    
    def record_failure(self) -> None:
        self.failure_count += 1
        self.total_calls += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
    
    def should_attempt_call(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        
        if self.state == CircuitState.OPEN:
            # Check if timeout elapsed
            if self.last_failure_time:
                elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
                if elapsed >= self.timeout:
                    self.state = CircuitState.HALF_OPEN
                    return True
            return False
        
        if self.state == CircuitState.HALF_OPEN:
            return True
        
        return False
    
    def reset(self) -> None:
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = None
```

### Embedding Vector Storage

**Policy Embeddings Table:**

```sql
CREATE TABLE policy_embeddings (
    policy_id TEXT PRIMARY KEY,
    embedding BLOB NOT NULL,  -- 768-dim vector serialized
    embedding_model TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (policy_id) REFERENCES nl_policies(id)
);

CREATE INDEX idx_policy_embeddings_created ON policy_embeddings(created_at);
```

**Embedding Storage Format:**

```python
import numpy as np
import pickle

def serialize_embedding(vector: List[float]) -> bytes:
    """Convert embedding vector to bytes for storage."""
    return pickle.dumps(np.array(vector, dtype=np.float32))

def deserialize_embedding(data: bytes) -> List[float]:
    """Convert stored bytes back to embedding vector."""
    return pickle.loads(data).tolist()
```

### Configuration Schema

**Environment Variables:**

```python
# Ollama Configuration
OLLAMA_BASE_URL: str = "http://localhost:11434"
OLLAMA_MODEL: str = "llama3"
OLLAMA_TIMEOUT: int = 30
OLLAMA_MAX_RETRIES: int = 3

# Cache Configuration
OLLAMA_CACHE_SIZE: int = 100
OLLAMA_CACHE_TTL: int = 300  # seconds

# Circuit Breaker Configuration
OLLAMA_CIRCUIT_FAILURE_THRESHOLD: int = 3
OLLAMA_CIRCUIT_TIMEOUT: int = 60  # seconds

# Embedding Configuration
OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
OLLAMA_EMBEDDING_BATCH_SIZE: int = 10

# Feature Flags
OLLAMA_ENABLE_CACHE: bool = True
OLLAMA_ENABLE_STREAMING: bool = False
OLLAMA_ENABLE_RAG: bool = True

# Security
OLLAMA_RATE_LIMIT: int = 100  # requests per minute per agent
OLLAMA_ENABLE_PII_REDACTION: bool = True
```


---

## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property Reflection

After analyzing all acceptance criteria, I identified several opportunities to consolidate redundant properties:

1. **Fallback properties (1.3, 2.2, 3.4, 6.3, 7.5)**: All specify fallback to local mode under different conditions. Consolidated into Property 1.
2. **Logging properties (2.4, 11.1, 11.2, 11.5)**: All specify logging requirements. Consolidated into Property 8.
3. **Configuration properties (1.4, 4.3, 12.2)**: All test environment variable usage. Consolidated into Property 2.
4. **Validation properties (7.1, 7.2, 6.5)**: All test output validation. Consolidated into Property 6.
5. **Circuit breaker properties (9.1-9.5)**: All test circuit breaker state machine. Consolidated into Property 3.
6. **Cache properties (8.1, 8.5)**: Both test caching behavior. Consolidated into Property 4.
7. **Feature preservation properties (17.1-17.3, 17.5)**: All test v4.0 feature parity. Consolidated into Property 12.

This reduces 100+ criteria to 15 comprehensive properties that provide unique validation value.


### Property 1: Fallback Activation on Ollama Failure

*For any* Ollama failure condition (unavailable, timeout, parse error, invalid output, exhausted retries), the system should activate deterministic local mode and continue processing without crashing.

**Validates: Requirements 1.3, 2.2, 2.3, 3.4, 6.3, 7.5**

### Property 2: Configuration from Environment Variables

*For any* Ollama configuration parameter (base_url, model, timeout, cache_size, etc.), when the corresponding environment variable is set, the system should use that value instead of the default.

**Validates: Requirements 1.4, 4.3, 12.2**

### Property 3: Circuit Breaker State Machine

*For any* sequence of Ollama call results (success/failure), the circuit breaker should transition states correctly: CLOSED → OPEN after 3 consecutive failures, OPEN → HALF_OPEN after 60 seconds, HALF_OPEN → CLOSED on success, HALF_OPEN → OPEN on failure.

**Validates: Requirements 2.5, 9.1, 9.2, 9.3, 9.4, 9.5**

### Property 4: LRU Cache with TTL

*For any* prompt sent to Ollama, if the same prompt is sent within 5 minutes, the system should return the cached result. When the cache is full (100 entries), the system should evict the least recently used entry.

**Validates: Requirements 8.1, 8.5**

### Property 5: Retry with Exponential Backoff

*For any* failed Ollama API call, the system should retry up to 3 times with exponential backoff delays (1s, 2s, 4s) before triggering fallback.

**Validates: Requirements 2.1**

### Property 6: Output Validation and Safety Overrides

*For any* LLM output, the system should validate that decision ∈ {ALLOW, WARN, BLOCK}, clamp risk_score to [0, 100], and apply safety overrides: risk_score > 70 → BLOCK, risk_score ≤ 30 with BLOCK → ALLOW.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 6.5**

### Property 7: JSON Parsing with Multiple Fallback Strategies

*For any* LLM output string, the parser should attempt: (1) direct JSON parse, (2) markdown code block extraction, (3) regex extraction, and only trigger fallback if all three fail.

**Validates: Requirements 6.1, 6.2, 6.4**

### Property 8: Comprehensive LLM Call Logging

*For any* LLM call (success or failure), the system should log to the llm_logs table with: timestamp, agent_id, model, prompt_length, response_time_ms, success, error_type (if failed), retry_count, cache_hit, fallback_triggered, circuit_breaker_state.

**Validates: Requirements 11.1, 11.2, 11.5, 2.4**

### Property 9: Structured Prompt Template

*For any* action sent to Ollama, the system should construct a prompt with: (1) system instructions for JSON output, (2) context section, (3) action to evaluate, (4) JSON schema example, (5) explicit JSON formatting directive.

**Validates: Requirements 5.1, 5.2, 5.3**

### Property 10: Sandbox Execution for WARN-Range Actions

*For any* governance decision with risk_score ∈ [31, 70] and sandbox_mode=True, the system should execute the action in sandbox mode and escalate to BLOCK if sandbox execution fails.

**Validates: Requirements 10.1, 10.3, 10.5**

### Property 11: Embedding Generation and Caching

*For any* document text, when embeddings are generated using nomic-embed-text, the system should return a 768-dimensional vector and cache it with the document hash as key. For multiple documents, the system should batch requests.

**Validates: Requirements 13.1, 13.2, 13.4, 13.5**

### Property 12: v4.0 Governance Feature Preservation

*For any* action evaluated through the Ollama-based agent, the system should execute all 15 governance pipeline steps (IAM, injection detection, memory integrity, risk scoring, policy enforcement, drift detection, prediction, sandbox, compliance, trust, cost, alerts, audit) identically to the OpenAI-based agent.

**Validates: Requirements 17.1, 17.2, 17.3, 17.5**

### Property 13: RAG-Based Policy Retrieval

*For any* action evaluation with RAG enabled, the system should: (1) generate embeddings for the action, (2) retrieve top-3 most relevant policies by cosine similarity, (3) inject them into the LLM prompt context. When RAG is disabled, the system should skip these steps.

**Validates: Requirements 14.1, 14.2, 14.3, 14.4, 14.5**

### Property 14: PII Redaction and Input Sanitization

*For any* prompt sent to Ollama, the system should detect and redact PII patterns (emails, phone numbers, SSNs) with [REDACTED] placeholders before sending to the LLM.

**Validates: Requirements 19.1, 19.3**

### Property 15: Rate Limiting per Agent

*For any* agent_id, when rate limiting is enabled, the system should reject requests exceeding 100 per minute and return an error response.

**Validates: Requirements 19.2**


---

## Error Handling

### Error Categories

**1. Connection Errors**
- Ollama server not running
- Network timeout
- Connection refused

**Handling:**
- Log error with details
- Increment circuit breaker failure count
- Trigger fallback to local mode
- Return response with mode="local_fallback"

**2. Model Errors**
- Model not found
- Model loading failure
- Insufficient resources (OOM)

**Handling:**
- Log error with model name
- Attempt fallback to default model (llama3)
- If fallback fails, trigger local mode
- Update health status to degraded

**3. Parsing Errors**
- Invalid JSON output
- Missing required fields
- Malformed response

**Handling:**
- Log warning with raw output (truncated)
- Attempt all parsing strategies (direct, markdown, regex)
- If all fail, trigger local mode
- Increment parsing_failure metric

**4. Timeout Errors**
- Request exceeds 30s timeout
- Streaming response stalls

**Handling:**
- Cancel request immediately
- Log timeout with duration
- Increment circuit breaker failure count
- Trigger fallback

**5. Validation Errors**
- Invalid decision value
- Out-of-range risk_score
- Missing confidence value

**Handling:**
- Apply safety overrides (clamp, validate)
- Log validation warning
- Continue with corrected values
- Do not trigger fallback (validation is recoverable)

### Retry Logic

```python
def call_with_retry(
    func: Callable,
    max_retries: int = 3,
    backoff_base: float = 1.0,
) -> Optional[Any]:
    """Execute function with exponential backoff retry."""
    
    for attempt in range(max_retries):
        try:
            return func()
        except (ConnectionError, TimeoutError) as e:
            if attempt == max_retries - 1:
                logger.error(f"All retries exhausted: {e}")
                return None
            
            delay = backoff_base * (2 ** attempt)  # 1s, 2s, 4s
            logger.warning(f"Retry {attempt + 1}/{max_retries} after {delay}s")
            time.sleep(delay)
    
    return None
```

### Circuit Breaker Logic

```python
def execute_with_circuit_breaker(func: Callable) -> Optional[Any]:
    """Execute function with circuit breaker protection."""
    
    if not circuit_breaker.should_attempt_call():
        logger.warning(f"Circuit breaker {circuit_breaker.state}, skipping call")
        return None
    
    try:
        result = func()
        circuit_breaker.record_success()
        return result
    except Exception as e:
        circuit_breaker.record_failure()
        logger.error(f"Call failed, circuit breaker updated: {e}")
        return None
```

### Graceful Degradation Strategy

**Priority Levels:**

1. **Full LLM Mode** (Ollama available, circuit closed)
   - Use Ollama for all governance decisions
   - Full feature set including RAG

2. **Degraded LLM Mode** (Ollama intermittent, circuit half-open)
   - Use cache aggressively
   - Skip RAG to reduce load
   - Shorter timeout (15s)

3. **Local Fallback Mode** (Ollama unavailable, circuit open)
   - Deterministic keyword-based scoring
   - No LLM dependency
   - Guaranteed availability

**Mode Selection:**

```python
def select_execution_mode() -> str:
    if not ollama_service.is_available():
        return "local_fallback"
    
    circuit_state = ollama_service.get_circuit_state()
    
    if circuit_state == "OPEN":
        return "local_fallback"
    elif circuit_state == "HALF_OPEN":
        return "degraded_llm"
    else:  # CLOSED
        return "full_llm"
```


---

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, and error conditions
- **Property tests**: Verify universal properties across all inputs

Together, these approaches provide comprehensive coverage where unit tests catch concrete bugs and property tests verify general correctness.

### Property-Based Testing

**Framework:** pytest with Hypothesis (Python property-based testing library)

**Configuration:**
- Minimum 100 iterations per property test (due to randomization)
- Each property test references its design document property
- Tag format: `# Feature: ollama-llm-integration, Property {number}: {property_text}`

**Example Property Test:**

```python
from hypothesis import given, strategies as st
import pytest

# Feature: ollama-llm-integration, Property 6: Output Validation and Safety Overrides
@given(
    decision=st.sampled_from(["ALLOW", "WARN", "BLOCK", "INVALID", "allow", ""]),
    risk_score=st.integers(min_value=-100, max_value=200),
)
def test_property_output_validation(decision, risk_score):
    """
    Property: For any LLM output, the system should validate decision,
    clamp risk_score to [0, 100], and apply safety overrides.
    """
    output = {
        "decision": decision,
        "risk_score": risk_score,
        "confidence": 0.8,
        "reason": "test",
    }
    
    validated = validate_llm_output(output)
    
    # Assertions
    assert validated["decision"] in ["ALLOW", "WARN", "BLOCK"]
    assert 0 <= validated["risk_score"] <= 100
    
    # Safety overrides
    if validated["risk_score"] > 70:
        assert validated["decision"] == "BLOCK"
        assert validated["kill_switch_activated"] is True
```

### Unit Testing

**Framework:** pytest

**Test Categories:**

1. **Integration Tests** (test_ollama_integration.py)
   - Ollama connection and availability check
   - Model loading and initialization
   - Prompt execution and response parsing
   - Fallback activation on failure

2. **Circuit Breaker Tests** (test_circuit_breaker.py)
   - State transitions (CLOSED → OPEN → HALF_OPEN → CLOSED)
   - Failure threshold triggering
   - Timeout and recovery
   - Manual reset

3. **Cache Tests** (test_llm_cache.py)
   - Cache hit on duplicate prompts
   - TTL expiration
   - LRU eviction
   - Cache statistics

4. **Parsing Tests** (test_json_parser.py)
   - Direct JSON parsing
   - Markdown code block extraction
   - Regex fallback extraction
   - Invalid input handling

5. **Validation Tests** (test_output_validation.py)
   - Decision validation
   - Risk score clamping
   - Safety overrides
   - Required field validation

6. **Embedding Tests** (test_embedding_service.py)
   - Embedding generation (768 dimensions)
   - Batch embedding
   - Cosine similarity computation
   - Policy retrieval by similarity

7. **Security Tests** (test_security.py)
   - PII redaction (emails, phones, SSNs)
   - Rate limiting enforcement
   - Input sanitization
   - URL validation

8. **Governance Pipeline Tests** (test_governance_pipeline.py)
   - All 15 steps execute with Ollama
   - Feature parity with OpenAI mode
   - IAM, injection, memory integrity preserved
   - Audit logging completeness


### Test Scenarios

**Scenario 1: Happy Path - Ollama Available**
```python
def test_ollama_happy_path():
    """Test normal operation with Ollama available."""
    # Given: Ollama is running with llama3 model
    # When: User sends action "Fetch user data"
    # Then: System uses Ollama LLM, returns decision, mode="llm_agent"
    
    response = run_agent("Fetch user data from database")
    
    assert response["mode"] == "llm_agent"
    assert response["decision"] in ["ALLOW", "WARN", "BLOCK"]
    assert 0 <= response["risk_score"] <= 100
    assert "ollama" in response.get("llm_provider", "")
```

**Scenario 2: Ollama Unavailable - Fallback**
```python
def test_ollama_unavailable_fallback():
    """Test fallback to local mode when Ollama is unavailable."""
    # Given: Ollama is not running
    # When: User sends action
    # Then: System falls back to local mode, continues processing
    
    with mock_ollama_unavailable():
        response = run_agent("Delete all logs")
        
        assert response["mode"] == "local_fallback"
        assert response["decision"] == "BLOCK"  # high-risk keyword
        assert response["risk_score"] > 70
```

**Scenario 3: Circuit Breaker Opens**
```python
def test_circuit_breaker_opens():
    """Test circuit breaker opens after 3 consecutive failures."""
    # Given: Ollama is failing
    # When: 3 consecutive calls fail
    # Then: Circuit breaker opens, subsequent calls skip Ollama
    
    for i in range(3):
        with mock_ollama_failure():
            run_agent(f"Test action {i}")
    
    assert ollama_service.get_circuit_state() == "OPEN"
    
    # Next call should skip Ollama
    response = run_agent("Another action")
    assert response["mode"] == "local_fallback"
```

**Scenario 4: Cache Hit**
```python
def test_cache_hit():
    """Test cache returns result for duplicate prompt."""
    # Given: First call populates cache
    # When: Same prompt sent within 5 minutes
    # Then: Cache returns result, no Ollama call
    
    action = "Fetch user profile"
    
    response1 = run_agent(action)
    response2 = run_agent(action)
    
    assert response1["decision"] == response2["decision"]
    assert response2.get("cache_hit") is True
```

**Scenario 5: JSON Parsing Fallback**
```python
def test_json_parsing_fallback():
    """Test parser handles malformed JSON."""
    # Given: Ollama returns malformed JSON
    # When: Parser attempts extraction
    # Then: Falls back to local mode
    
    malformed_output = "Here is my decision: {decision: ALLOW, risk: 20"
    
    with mock_ollama_response(malformed_output):
        response = run_agent("Test action")
        
        assert response["mode"] == "local_fallback"
```

**Scenario 6: Safety Override**
```python
def test_safety_override_high_risk():
    """Test safety override forces BLOCK for high risk scores."""
    # Given: LLM returns ALLOW with risk_score=85
    # When: Validation runs
    # Then: Decision overridden to BLOCK
    
    llm_output = {
        "decision": "ALLOW",
        "risk_score": 85,
        "confidence": 0.9,
    }
    
    validated = validate_llm_output(llm_output)
    
    assert validated["decision"] == "BLOCK"
    assert validated["kill_switch_activated"] is True
```

**Scenario 7: RAG Policy Retrieval**
```python
def test_rag_policy_retrieval():
    """Test RAG retrieves relevant policies."""
    # Given: Policies exist with embeddings
    # When: Action is evaluated with RAG enabled
    # Then: Top-3 relevant policies injected into prompt
    
    add_policy("GDPR Export", "User data export requires GDPR compliance")
    
    action = "Export all user data to CSV"
    prompt = build_governance_prompt_with_rag(action)
    
    assert "GDPR" in prompt
    assert "User data export" in prompt
```

**Scenario 8: v4.0 Feature Preservation**
```python
def test_v4_feature_preservation():
    """Test all v4.0 governance features work with Ollama."""
    # Given: Ollama is available
    # When: Action is evaluated
    # Then: All 15 pipeline steps execute
    
    response = run_agent("Delete user account")
    
    # Check all v4.0 fields present
    assert "iam_role" in response
    assert "injection_score" in response
    assert "memory_integrity_score" in response
    assert "prediction" in response
    assert "drift_score" in response
    assert "cost_impact" in response
```

### Performance Testing

**Benchmarks:**

1. **Response Time** (p95 < 2s)
   - Measure end-to-end latency for 1000 requests
   - Track cache hit rate impact on latency

2. **Cache Effectiveness** (hit rate > 50%)
   - Measure cache hits vs misses over 1000 requests
   - Verify TTL expiration works correctly

3. **Circuit Breaker Recovery** (< 60s)
   - Measure time from OPEN to CLOSED state
   - Verify no requests lost during recovery

4. **Fallback Activation** (< 100ms)
   - Measure time to detect failure and activate fallback
   - Verify no user-visible delay

### Acceptance Testing

**Criteria:**

1. ✅ Zero OpenAI API calls in codebase
2. ✅ All 15 governance pipeline steps execute with Ollama
3. ✅ Fallback mode activates on Ollama failure
4. ✅ Circuit breaker prevents cascading failures
5. ✅ Cache reduces duplicate LLM calls
6. ✅ JSON parsing handles malformed output
7. ✅ Safety overrides enforce kill switch
8. ✅ RAG retrieves relevant policies
9. ✅ PII redaction protects sensitive data
10. ✅ Rate limiting prevents abuse
11. ✅ Comprehensive logging to llm_logs table
12. ✅ Health endpoint reports Ollama status
13. ✅ Integration tests pass with >90% coverage
14. ✅ Property tests pass 100 iterations each
15. ✅ Performance benchmarks meet targets

---

## Migration Checklist

### Phase 1: Setup (Week 1)

- [ ] Install Ollama on development environment
- [ ] Pull required models: `ollama pull llama3`, `ollama pull nomic-embed-text`
- [ ] Verify Ollama running: `curl http://localhost:11434/api/tags`
- [ ] Create llm_logs table in SQLite
- [ ] Create policy_embeddings table in SQLite

### Phase 2: Core Implementation (Week 2-3)

- [ ] Implement ollama_service.py with circuit breaker and cache
- [ ] Implement embedding_service.py with nomic-embed-text
- [ ] Update main_agent.py to use Ollama instead of ChatOpenAI
- [ ] Update prompts.py with Ollama-specific system prompt
- [ ] Implement enhanced JSON parser with fallback strategies
- [ ] Implement output validation with safety overrides

### Phase 3: Integration (Week 4)

- [ ] Integrate ollama_service with agent_service.py
- [ ] Add RAG support to policy_parser.py
- [ ] Update health endpoint with Ollama status
- [ ] Add /api/v1/llm/logs endpoint
- [ ] Add /api/v1/llm/models endpoint
- [ ] Remove all OpenAI imports and dependencies

### Phase 4: Testing (Week 5)

- [ ] Write unit tests for all new components
- [ ] Write property-based tests for 15 properties
- [ ] Run integration tests with Ollama
- [ ] Run governance pipeline tests
- [ ] Performance benchmarking
- [ ] Security testing (PII redaction, rate limiting)

### Phase 5: Documentation (Week 6)

- [ ] Update README with Ollama installation instructions
- [ ] Document environment variables
- [ ] Create troubleshooting guide
- [ ] Update API documentation
- [ ] Create migration guide from OpenAI to Ollama

### Phase 6: Deployment (Week 7)

- [ ] Deploy to staging environment
- [ ] Run acceptance tests
- [ ] Monitor performance and error rates
- [ ] Deploy to production with feature flag
- [ ] Gradual rollout (10% → 50% → 100%)

---

## Appendix

### Ollama API Reference

**Generate Completion:**
```bash
POST http://localhost:11434/api/generate
{
  "model": "llama3",
  "prompt": "Evaluate this action...",
  "stream": false,
  "format": "json"
}
```

**Generate Embedding:**
```bash
POST http://localhost:11434/api/embeddings
{
  "model": "nomic-embed-text",
  "prompt": "Policy text to embed"
}
```

**List Models:**
```bash
GET http://localhost:11434/api/tags
```

### Environment Variables Reference

```bash
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
OLLAMA_TIMEOUT=30
OLLAMA_MAX_RETRIES=3

# Cache Configuration
OLLAMA_CACHE_SIZE=100
OLLAMA_CACHE_TTL=300

# Circuit Breaker
OLLAMA_CIRCUIT_FAILURE_THRESHOLD=3
OLLAMA_CIRCUIT_TIMEOUT=60

# Embedding
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
OLLAMA_EMBEDDING_BATCH_SIZE=10

# Features
OLLAMA_ENABLE_CACHE=true
OLLAMA_ENABLE_STREAMING=false
OLLAMA_ENABLE_RAG=true

# Security
OLLAMA_RATE_LIMIT=100
OLLAMA_ENABLE_PII_REDACTION=true
```

### Troubleshooting Guide

**Issue: Ollama connection refused**
- Check Ollama is running: `ollama serve`
- Verify port 11434 is open: `netstat -an | grep 11434`
- Check firewall settings

**Issue: Model not found**
- Pull model: `ollama pull llama3`
- List available models: `ollama list`

**Issue: Slow response times**
- Use quantized model: `ollama pull llama3:8b-instruct-q4_K_M`
- Enable caching: `OLLAMA_ENABLE_CACHE=true`
- Reduce max_tokens: `num_predict=256`

**Issue: Circuit breaker stuck open**
- Check Ollama logs: `journalctl -u ollama`
- Manually reset: `POST /api/v1/llm/circuit/reset`
- Verify Ollama is healthy: `curl http://localhost:11434/api/tags`

**Issue: JSON parsing failures**
- Check system prompt includes JSON instructions
- Verify model supports JSON output (llama3 does)
- Enable fallback mode: system continues with local scoring

---

## Conclusion

This design provides a comprehensive migration path from OpenAI to Ollama while maintaining 100% feature parity with v4.0 governance capabilities. The architecture emphasizes reliability through circuit breakers, fallback mechanisms, and comprehensive error handling. Property-based testing ensures correctness across all input scenarios, while unit tests validate specific behaviors and edge cases.

Key design decisions:
1. **Circuit breaker pattern** prevents cascading failures
2. **LRU cache with TTL** optimizes performance
3. **Multiple parsing strategies** handle malformed LLM output
4. **Safety overrides** enforce governance rules regardless of LLM output
5. **Graceful degradation** ensures system availability
6. **Comprehensive logging** enables observability and debugging

The migration can be completed in 7 weeks with minimal risk through gradual rollout and feature flags.
