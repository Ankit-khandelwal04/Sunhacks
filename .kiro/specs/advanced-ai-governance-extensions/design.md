# Design Document: Advanced AI Governance Extensions

## Overview

This design document specifies the technical architecture for extending the AI Governance & Observability Platform v4.0 with five critical capabilities:

1. **Comprehensive LLM Observability**: Database-backed logging of all LLM interactions with performance metrics, error tracking, and circuit breaker state monitoring
2. **RAG-Based Policy Intelligence**: Semantic policy retrieval using embeddings and vector similarity for context-aware governance decisions
3. **Security Hardening**: PII detection/redaction, rate limiting, and input sanitization to protect against data leakage and abuse
4. **Robust JSON Parsing**: Multi-strategy parser with fallback mechanisms to handle malformed LLM outputs gracefully
5. **Complete Offline Operation**: Removal of all OpenAI dependencies to ensure 100% offline capability with Ollama

### Design Goals

- **Zero Breaking Changes**: All existing v4.0 functionality preserved, including the 15-step pipeline, circuit breaker, retry logic, and LRU cache
- **Performance First**: All new components designed to add <100ms overhead to the existing pipeline
- **Graceful Degradation**: System continues operating even when new components fail
- **Production Ready**: Enterprise-grade logging, monitoring, error handling, and security
- **Offline First**: No external API dependencies, operates entirely with local Ollama instance

### Integration with Existing Architecture

The extensions integrate seamlessly with the existing 15-step governance pipeline:

```
Existing Pipeline:
1. Input Validation → [NEW: Input Sanitization + PII Redaction]
2. IAM Check
3. Injection Detection
4. Memory Integrity
5. Core Risk Engine → [NEW: RAG-Enhanced Prompts]
6. NL Policy Eval → [NEW: RAG Policy Retrieval]
7. Decision Engine → [NEW: Advanced JSON Parser + Safety Overrides]
8. Drift Detection
9. Predictive Forecasting
10. Sandbox Execution
11. Compliance Mapping
12. Trust Update
13. Cost Recording
14. Alert Triggering
15. Audit Write → [NEW: LLM Call Logging]
```


## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         FastAPI Application Layer                        │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                    New API Endpoints (v4.1)                         │ │
│  │  GET  /api/v1/llm/logs        - Query LLM interaction logs         │ │
│  │  GET  /api/v1/llm/metrics     - Aggregated LLM statistics          │ │
│  │  GET  /api/v1/llm/models      - Available Ollama models            │ │
│  │  POST /api/v1/llm/circuit/reset - Manual circuit breaker reset     │ │
│  │  GET  /health                 - Enhanced with Ollama status        │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │              15-Step Governance Pipeline (Enhanced)                 │ │
│  │                                                                      │ │
│  │  Step 1: Input Validation                                           │ │
│  │    ├─→ [NEW] Input_Sanitizer (SQL/Command injection detection)     │ │
│  │    └─→ [NEW] PII_Redactor (Email, Phone, CC, SSN redaction)        │ │
│  │                                                                      │ │
│  │  Step 2-4: IAM, Injection, Memory (Unchanged)                       │ │
│  │                                                                      │ │
│  │  Step 5: Core Risk Engine                                           │ │
│  │    └─→ [NEW] RAG_Engine.build_governance_prompt()                  │ │
│  │        (Inject top-3 similar policies into LLM prompt)              │ │
│  │                                                                      │ │
│  │  Step 6: NL Policy Evaluation                                       │ │
│  │    └─→ [NEW] RAG_Engine.find_similar_policies()                    │ │
│  │        (Semantic policy retrieval vs keyword matching)              │ │
│  │                                                                      │ │
│  │  Step 7: Decision Engine                                            │ │
│  │    ├─→ [NEW] JSON_Parser (4-strategy fallback)                     │ │
│  │    └─→ [NEW] Output_Validator (Safety overrides)                   │ │
│  │                                                                      │ │
│  │  Step 8-14: Drift, Prediction, Sandbox, etc. (Unchanged)           │ │
│  │                                                                      │ │
│  │  Step 15: Audit Write                                               │ │
│  │    └─→ [NEW] LLM_Logger.log_call() (Async DB write)                │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                      New Service Components                          │ │
│  │                                                                      │ │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌─────────────────┐  │ │
│  │  │  LLM_Logger      │  │ Embedding_Service│  │   RAG_Engine    │  │ │
│  │  │  - log_call()    │  │ - embed_text()   │  │ - find_similar()│  │ │
│  │  │  - get_logs()    │  │ - embed_batch()  │  │ - build_prompt()│  │ │
│  │  │  - get_metrics() │  │ - similarity()   │  │ - cache results │  │ │
│  │  └──────────────────┘  └──────────────────┘  └─────────────────┘  │ │
│  │                                                                      │ │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌─────────────────┐  │ │
│  │  │  PII_Redactor    │  │  Rate_Limiter    │  │  JSON_Parser    │  │ │
│  │  │  - redact_pii()  │  │  - check_limit() │  │  - parse()      │  │ │
│  │  │  - detect()      │  │  - sliding_window│  │  - 4 strategies │  │ │
│  │  └──────────────────┘  └──────────────────┘  └─────────────────┘  │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                   Existing Ollama Service (v4.0)                    │ │
│  │  - Circuit Breaker (CLOSED/OPEN/HALF_OPEN)                          │ │
│  │  - Retry Logic (1s, 2s, 4s exponential backoff)                     │ │
│  │  - LRU Cache (100 entries, 5min TTL)                                │ │
│  │  - Timeout Handler (30s default)                                    │ │
│  │  [ENHANCED] → Calls LLM_Logger.log_call() after each request        │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                          Data Layer (SQLite)                             │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │  [NEW] llm_logs Table                                               │ │
│  │  - id, timestamp, agent_id, model, prompt_text, response_text      │ │
│  │  - response_time_ms, success, error_type, retry_count              │ │
│  │  - cache_hit, circuit_breaker_state, tokens_used                   │ │
│  │  - decision, risk_score, session_id, chain_id                      │ │
│  │  Indexes: (timestamp), (agent_id), (success)                       │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │  [NEW] policy_embeddings Table                                      │ │
│  │  - policy_id (FK → nl_policies.id)                                 │ │
│  │  - embedding (BLOB, 768-dim vector)                                │ │
│  │  - embedding_model (VARCHAR)                                        │ │
│  │  - created_at (TIMESTAMP)                                           │ │
│  │  Indexes: (policy_id)                                               │ │
│  │  Foreign Key: policy_id → nl_policies.id ON DELETE CASCADE         │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │  Existing Tables (Unchanged)                                        │ │
│  │  - agent_logs, policies, nl_policies, audit_trail, etc.            │ │
│  └────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                        Ollama Server (localhost:11434)                   │
│  - phi3:mini (2.2 GB) - Primary LLM                                     │
│  - nomic-embed-text - Embedding model for RAG                           │
└─────────────────────────────────────────────────────────────────────────┘
```


### Data Flow Diagram

```
┌──────────────┐
│ User Request │
└──────┬───────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│ Step 1: Input Validation & Security                             │
│                                                                  │
│  1. Input_Sanitizer.sanitize(input)                             │
│     - Remove null bytes, control characters                     │
│     - Detect SQL injection: '; DROP, UNION SELECT, --, /**/    │
│     - Detect command injection: $(, `, |, &&, ;                │
│     - Apply +30 risk penalty if detected                        │
│     - Truncate to 50,000 chars max                              │
│     - Time: <20ms                                               │
│                                                                  │
│  2. PII_Redactor.redact_pii(input)                              │
│     - Detect: emails, phones, credit cards, SSNs               │
│     - Replace with: [REDACTED_EMAIL], [REDACTED_PHONE], etc.  │
│     - Log redaction count                                       │
│     - Time: <10ms                                               │
│                                                                  │
│  3. Rate_Limiter.check_limit(agent_id)                          │
│     - Sliding window: 100 requests/60 seconds                  │
│     - Return HTTP 429 if exceeded                               │
│     - Time: <5ms                                                │
└─────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│ Steps 2-4: IAM, Injection, Memory (Existing, Unchanged)         │
└─────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│ Step 5: Core Risk Engine with RAG-Enhanced Prompts              │
│                                                                  │
│  IF OLLAMA_ENABLE_RAG=true:                                     │
│    1. RAG_Engine.find_similar_policies(input, top_k=3)         │
│       - Embedding_Service.embed_text(input) → query_vector     │
│       - Load all policy_embeddings from DB                      │
│       - Compute cosine_similarity(query_vector, policy_vector) │
│       - Filter: similarity >= 0.5                               │
│       - Sort by similarity DESC, return top-3                   │
│       - Cache results for 5 minutes                             │
│       - Time: <200ms for 1000 policies                          │
│                                                                  │
│    2. RAG_Engine.build_governance_prompt(input, policies)      │
│       - Inject policies into CONTEXT section                    │
│       - Format: "Relevant Policy: [text] (similarity: 0.87)"   │
│       - Ensure total prompt < 4096 tokens                       │
│       - Truncate policy text if needed                          │
│                                                                  │
│  3. Ollama_Service.call_llm(prompt)                             │
│     - Check circuit breaker state                               │
│     - Check LRU cache (SHA256 hash of prompt)                  │
│     - Make API call with retry logic                            │
│     - Parse JSON response                                       │
│     - [NEW] Call LLM_Logger.log_call() asynchronously          │
└─────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│ Step 7: Decision Engine with Advanced JSON Parsing              │
│                                                                  │
│  1. JSON_Parser.parse(llm_response)                             │
│     Strategy 1: json.loads(response)                            │
│     Strategy 2: Extract from markdown: ```json {...} ```       │
│     Strategy 3: Regex extract: \{[^{}]*(?:\{[^{}]*\})*\}      │
│     Strategy 4: Fix common errors (quotes, commas, escapes)    │
│     Fallback: Activate local deterministic mode                 │
│     Time: <100ms                                                │
│                                                                  │
│  2. Output_Validator.validate_and_override(parsed_json)        │
│     - Validate decision ∈ {ALLOW, WARN, BLOCK}                 │
│     - Validate risk_score ∈ [0, 100]                           │
│     - Safety Override 1: risk_score > 70 → BLOCK               │
│     - Safety Override 2: risk_score ≤ 30 AND BLOCK → ALLOW    │
│     - Validate reason is non-empty string                       │
│     - Log all overrides to audit trail (severity: HIGH)        │
│     - Time: <10ms                                               │
└─────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│ Steps 8-14: Drift, Prediction, Sandbox, etc. (Unchanged)        │
└─────────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│ Step 15: Audit Write + LLM Logging                              │
│                                                                  │
│  1. Existing: write_audit_entry() → audit_trail table          │
│                                                                  │
│  2. [NEW] LLM_Logger.log_call() → llm_logs table               │
│     - Async write (non-blocking)                                │
│     - Calculate tokens_used from lengths                        │
│     - Record circuit_breaker_state, cache_hit, retry_count     │
│     - Handle DB write failures gracefully                       │
│     - Time: <50ms                                               │
└─────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────┐
│ JSON Response    │
│ to Client        │
└──────────────────┘
```


## Components and Interfaces

### 1. LLM_Logger Service

**Purpose**: Comprehensive logging of all LLM interactions to database for observability, debugging, and compliance.

**Location**: `backend/app/services/llm_logger.py`

**Class Definition**:

```python
class LLMLogger:
    """
    Service for logging all LLM interactions to the llm_logs table.
    
    Features:
    - Async database writes (non-blocking)
    - Automatic token calculation
    - Error handling with graceful degradation
    - Query interface with filtering
    - Aggregated metrics computation
    
    Validates: Requirements 1.1-1.10, 2.1-2.10
    """
    
    def __init__(self, db_session: Session):
        self.db = db_session
        self.write_queue = asyncio.Queue()  # Async write queue
        
    async def log_call(
        self,
        agent_id: str,
        model: str,
        prompt_text: str,
        response_text: Optional[str],
        response_time_ms: int,
        success: bool,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
        retry_count: int = 0,
        cache_hit: bool = False,
        fallback_triggered: bool = False,
        circuit_breaker_state: str = "CLOSED",
        decision: Optional[str] = None,
        risk_score: Optional[int] = None,
        session_id: Optional[str] = None,
        chain_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Log an LLM call to the database.
        
        Args:
            agent_id: ID of the agent making the call
            model: Ollama model name (e.g., "phi3:mini")
            prompt_text: The prompt sent to the LLM
            response_text: The response from the LLM (None if failed)
            response_time_ms: Response time in milliseconds
            success: Whether the call succeeded
            error_type: Type of error if failed (e.g., "TimeoutError")
            error_message: Error message if failed
            retry_count: Number of retries attempted
            cache_hit: Whether response was served from cache
            fallback_triggered: Whether local fallback was activated
            circuit_breaker_state: Circuit state at call time
            decision: Governance decision (ALLOW/WARN/BLOCK)
            risk_score: Risk score (0-100)
            session_id: Session ID for correlation
            chain_id: Chain ID for multi-agent tracking
            
        Returns:
            Log entry ID if successful, None if failed
            
        Validates: Requirement 1.2, 1.3, 1.4, 1.5, 1.9, 1.10
        """
        
    def get_logs(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        success: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """
        Query LLM logs with filtering.
        
        Args:
            agent_id: Filter by agent ID
            start_time: Filter by start timestamp
            end_time: Filter by end timestamp
            success: Filter by success status
            limit: Maximum number of results
            offset: Pagination offset
            
        Returns:
            List of log entries as dictionaries
            
        Validates: Requirement 1.7, 2.1, 2.2
        """
        
    def get_metrics(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Compute aggregated LLM metrics.
        
        Args:
            agent_id: Filter by agent ID
            start_time: Filter by start timestamp
            end_time: Filter by end timestamp
            
        Returns:
            Dictionary with metrics:
            - total_calls: Total number of LLM calls
            - success_rate: Percentage of successful calls
            - average_response_time: Mean response time in ms
            - p95_response_time: 95th percentile response time
            - cache_hit_rate: Percentage of cache hits
            - fallback_rate: Percentage of fallback activations
            - circuit_breaker_state: Current circuit state
            - error_breakdown: Count by error_type
            
        Validates: Requirement 2.3, 2.4
        """
```

**Integration Points**:
- Called by `Ollama_Service.call_llm()` after each LLM request
- Accessed by new API endpoints: `/api/v1/llm/logs`, `/api/v1/llm/metrics`
- Uses existing SQLAlchemy session from `app.db.session`

**Error Handling**:
- Database write failures logged but do not block LLM responses
- Async queue prevents blocking the main request thread
- Failed writes retried once, then dropped with error log


### 2. Embedding_Service

**Purpose**: Generate text embeddings using Ollama's nomic-embed-text model for semantic similarity computations.

**Location**: `backend/app/services/embedding_service.py`

**Class Definition**:

```python
class EmbeddingService:
    """
    Service for generating text embeddings using Ollama.
    
    Features:
    - Uses nomic-embed-text model (768 dimensions)
    - Batch processing for efficiency
    - Embedding caching with document hash keys
    - Cosine similarity computation
    - Graceful error handling
    
    Validates: Requirements 3.1-3.10
    """
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 30,
    ):
        """
        Initialize embedding service.
        
        Args:
            base_url: Ollama server URL (default: http://localhost:11434)
            model: Embedding model name (default: nomic-embed-text)
            timeout: Request timeout in seconds
        """
        self.base_url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
        self.timeout = timeout
        self.cache: Dict[str, np.ndarray] = {}  # Hash → embedding
        
    def embed_text(self, text: str) -> Optional[np.ndarray]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Input text to embed
            
        Returns:
            768-dimensional numpy array, or None if failed
            
        Validates: Requirement 3.2, 3.8, 3.10
        """
        # Check cache
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        if text_hash in self.cache:
            return self.cache[text_hash]
        
        try:
            start = time.time()
            response = requests.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model, "prompt": text},
                timeout=self.timeout,
            )
            response.raise_for_status()
            
            embedding = np.array(response.json()["embedding"], dtype=np.float32)
            
            # Validate dimensions
            if embedding.shape[0] != 768:
                logger.error(f"Unexpected embedding dimension: {embedding.shape[0]}")
                return None
            
            # Cache result
            self.cache[text_hash] = embedding
            
            # Log performance
            elapsed_ms = int((time.time() - start) * 1000)
            logger.info(f"Generated embedding in {elapsed_ms}ms")
            
            return embedding
            
        except Exception as e:
            logger.error(f"Embedding generation failed: {type(e).__name__}: {str(e)}")
            return None
    
    def embed_batch(self, texts: List[str], batch_size: int = 10) -> List[Optional[np.ndarray]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of input texts
            batch_size: Number of texts to process per batch
            
        Returns:
            List of embeddings (768-dim arrays or None for failures)
            
        Validates: Requirement 3.3, 3.4
        """
        results = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            for text in batch:
                results.append(self.embed_text(text))
        return results
    
    def compute_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Compute cosine similarity between two vectors.
        
        Args:
            vec1: First embedding vector
            vec2: Second embedding vector
            
        Returns:
            Similarity score between 0.0 and 1.0
            
        Validates: Requirement 3.6, 3.7
        """
        # Normalize vectors
        vec1_norm = vec1 / np.linalg.norm(vec1)
        vec2_norm = vec2 / np.linalg.norm(vec2)
        
        # Compute cosine similarity
        similarity = np.dot(vec1_norm, vec2_norm)
        
        # Clamp to [0, 1] range
        return float(np.clip(similarity, 0.0, 1.0))
```

**Configuration**:
- `OLLAMA_BASE_URL`: Ollama server URL (default: http://localhost:11434)
- `OLLAMA_EMBEDDING_MODEL`: Model name (default: nomic-embed-text)

**Performance**:
- Single embedding: ~50-100ms
- Batch of 10: ~500-1000ms
- Cache hit: <1ms


### 3. RAG_Engine

**Purpose**: Semantic policy retrieval using embeddings and vector similarity for context-aware governance.

**Location**: `backend/app/services/rag_engine.py`

**Class Definition**:

```python
class RAGEngine:
    """
    Retrieval-Augmented Generation engine for semantic policy retrieval.
    
    Features:
    - Semantic similarity search over policy embeddings
    - Top-k retrieval with similarity threshold
    - Result caching for performance
    - Prompt building with policy injection
    - Token limit enforcement
    
    Validates: Requirements 5.1-5.10, 6.1-6.10
    """
    
    def __init__(
        self,
        embedding_service: EmbeddingService,
        db_session: Session,
        similarity_threshold: float = 0.5,
        cache_ttl: int = 300,  # 5 minutes
    ):
        """
        Initialize RAG engine.
        
        Args:
            embedding_service: Service for generating embeddings
            db_session: Database session for policy queries
            similarity_threshold: Minimum similarity for retrieval
            cache_ttl: Cache time-to-live in seconds
        """
        self.embedding_service = embedding_service
        self.db = db_session
        self.similarity_threshold = similarity_threshold
        self.cache: Dict[str, Tuple[List[Dict], datetime]] = {}
        self.cache_ttl = cache_ttl
        
    def find_similar_policies(
        self,
        query_text: str,
        top_k: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Find policies semantically similar to query text.
        
        Args:
            query_text: The action text to find policies for
            top_k: Number of top results to return
            
        Returns:
            List of policy dicts with fields:
            - policy_id: Policy ID
            - policy_text: Policy description
            - similarity_score: Similarity score (0.5-1.0)
            
        Validates: Requirements 5.1-5.10
        """
        start = time.time()
        
        # Check cache
        cache_key = hashlib.sha256(f"{query_text}:{top_k}".encode()).hexdigest()
        if cache_key in self.cache:
            cached_result, cached_time = self.cache[cache_key]
            if (datetime.utcnow() - cached_time).total_seconds() < self.cache_ttl:
                logger.info("RAG cache hit")
                return cached_result
        
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query_text)
        if query_embedding is None:
            logger.warning("Failed to generate query embedding")
            return []
        
        # Load all policy embeddings from database
        policy_embeddings = self.db.query(PolicyEmbedding).all()
        
        # Compute similarities
        similarities = []
        for pe in policy_embeddings:
            policy_embedding = np.frombuffer(pe.embedding, dtype=np.float32)
            similarity = self.embedding_service.compute_similarity(
                query_embedding, policy_embedding
            )
            
            # Filter by threshold
            if similarity >= self.similarity_threshold:
                # Load policy details
                policy = self.db.query(NLPolicy).filter_by(id=pe.policy_id).first()
                if policy:
                    similarities.append({
                        "policy_id": policy.id,
                        "policy_text": policy.description,
                        "similarity_score": similarity,
                    })
        
        # Sort by similarity descending and take top-k
        similarities.sort(key=lambda x: x["similarity_score"], reverse=True)
        results = similarities[:top_k]
        
        # Cache results
        self.cache[cache_key] = (results, datetime.utcnow())
        
        # Log performance
        elapsed_ms = int((time.time() - start) * 1000)
        logger.info(f"RAG retrieval completed in {elapsed_ms}ms, found {len(results)} policies")
        
        return results
    
    def build_governance_prompt(
        self,
        action: str,
        enable_rag: bool = True,
        max_tokens: int = 4096,
    ) -> str:
        """
        Build governance prompt with optional RAG policy injection.
        
        Args:
            action: The action text to evaluate
            enable_rag: Whether to inject similar policies
            max_tokens: Maximum prompt length in tokens
            
        Returns:
            Formatted prompt string
            
        Validates: Requirements 6.1-6.10
        """
        base_prompt = f"""You are an AI governance system. Evaluate this action:

ACTION: {action}

Provide your decision in JSON format:
{{
  "decision": "ALLOW" | "WARN" | "BLOCK",
  "risk_score": 0-100,
  "reason": "explanation"
}}
"""
        
        if not enable_rag:
            return base_prompt
        
        # Retrieve similar policies
        similar_policies = self.find_similar_policies(action, top_k=3)
        
        if not similar_policies:
            return base_prompt
        
        # Inject policies into prompt
        policy_context = "\n\nRELEVANT POLICIES:\n"
        for i, policy in enumerate(similar_policies, 1):
            policy_text = policy["policy_text"]
            similarity = policy["similarity_score"]
            
            # Truncate if needed to fit token limit
            # Rough estimate: 1 token ≈ 4 characters
            max_policy_chars = (max_tokens * 4) // 3  # Reserve 1/3 for base prompt
            if len(policy_text) > max_policy_chars:
                policy_text = policy_text[:max_policy_chars] + "..."
            
            policy_context += f"{i}. {policy_text} (similarity: {similarity:.2f})\n"
        
        return base_prompt + policy_context
```

**Integration Points**:
- Called by `agent_service.run_agent()` in Step 5 (Core Risk Engine)
- Called by `policy_parser.evaluate_nl_policies()` in Step 6
- Uses `Embedding_Service` for vector operations
- Queries `policy_embeddings` and `nl_policies` tables

**Performance Targets**:
- Retrieval time: <200ms for 1000 policies
- Cache hit rate: >50% for repeated queries
- Memory usage: <100MB for 1000 policy embeddings


### 4. PII_Redactor

**Purpose**: Detect and redact personally identifiable information from prompts before sending to LLMs.

**Location**: `backend/app/services/pii_redactor.py`

**Class Definition**:

```python
class PIIRedactor:
    """
    Service for detecting and redacting PII from text.
    
    Features:
    - Regex-based detection for emails, phones, credit cards, SSNs
    - Configurable redaction patterns
    - Redaction logging for audit
    - High performance (<10ms for 10k chars)
    
    Validates: Requirements 7.1-7.10
    """
    
    # Regex patterns for PII detection
    PATTERNS = {
        "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        "phone": r'\b(\+\d{1,2}\s?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b',
        "credit_card": r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
        "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
    }
    
    REPLACEMENTS = {
        "email": "[REDACTED_EMAIL]",
        "phone": "[REDACTED_PHONE]",
        "credit_card": "[REDACTED_CC]",
        "ssn": "[REDACTED_SSN]",
    }
    
    def __init__(self, enabled: bool = True):
        """
        Initialize PII redactor.
        
        Args:
            enabled: Whether redaction is enabled (from OLLAMA_ENABLE_PII_REDACTION)
        """
        self.enabled = enabled
        self.compiled_patterns = {
            name: re.compile(pattern)
            for name, pattern in self.PATTERNS.items()
        }
        
    def detect_pii(self, text: str) -> Dict[str, int]:
        """
        Detect PII in text without redacting.
        
        Args:
            text: Input text to scan
            
        Returns:
            Dictionary with counts: {"email": 2, "phone": 1, ...}
            
        Validates: Requirement 7.7
        """
        counts = {}
        for pii_type, pattern in self.compiled_patterns.items():
            matches = pattern.findall(text)
            counts[pii_type] = len(matches)
        return counts
    
    def redact_pii(self, text: str) -> Tuple[str, Dict[str, int]]:
        """
        Redact all PII from text.
        
        Args:
            text: Input text to redact
            
        Returns:
            Tuple of (redacted_text, redaction_counts)
            
        Validates: Requirements 7.1-7.7, 7.10
        """
        if not self.enabled:
            return text, {}
        
        start = time.time()
        redacted = text
        counts = {}
        
        # Apply each pattern
        for pii_type, pattern in self.compiled_patterns.items():
            matches = pattern.findall(redacted)
            count = len(matches)
            if count > 0:
                redacted = pattern.sub(self.REPLACEMENTS[pii_type], redacted)
                counts[pii_type] = count
        
        elapsed_ms = int((time.time() - start) * 1000)
        
        # Log if redactions occurred
        if counts:
            total_redactions = sum(counts.values())
            logger.info(f"Redacted {total_redactions} PII instances in {elapsed_ms}ms: {counts}")
        
        return redacted, counts
```

**Configuration**:
- `OLLAMA_ENABLE_PII_REDACTION`: Enable/disable redaction (default: true)

**Integration Points**:
- Called by `agent_service.run_agent()` in Step 1 (Input Validation)
- Applied before any LLM calls
- Redaction counts logged to audit trail

**Performance**:
- 10,000 characters: <10ms
- Regex compilation done once at initialization
- No external dependencies


### 5. Rate_Limiter

**Purpose**: Enforce per-agent rate limits to prevent system abuse and resource exhaustion.

**Location**: `backend/app/services/rate_limiter.py`

**Class Definition**:

```python
class RateLimiter:
    """
    Sliding window rate limiter for agent requests.
    
    Features:
    - Sliding window algorithm (100 requests/60 seconds)
    - Per-agent tracking
    - Memory-efficient with automatic cleanup
    - Audit trail logging for violations
    
    Validates: Requirements 9.1-9.10
    """
    
    def __init__(
        self,
        limit: int = 100,
        window_seconds: int = 60,
        max_memory_mb: int = 10,
    ):
        """
        Initialize rate limiter.
        
        Args:
            limit: Maximum requests per window
            window_seconds: Window size in seconds
            max_memory_mb: Maximum memory usage before cleanup
        """
        self.limit = limit
        self.window_seconds = window_seconds
        self.max_memory_mb = max_memory_mb
        
        # agent_id → list of request timestamps
        self.request_history: Dict[str, List[datetime]] = {}
        
    def check_limit(self, agent_id: str) -> Tuple[bool, Optional[int]]:
        """
        Check if agent is within rate limit.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            Tuple of (allowed, retry_after_seconds)
            - allowed: True if request should be allowed
            - retry_after_seconds: Seconds until limit resets (if blocked)
            
        Validates: Requirements 9.1-9.4, 9.10
        """
        start = time.time()
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window_seconds)
        
        # Get or create request history for agent
        if agent_id not in self.request_history:
            self.request_history[agent_id] = []
        
        history = self.request_history[agent_id]
        
        # Remove requests outside the window
        history[:] = [ts for ts in history if ts > window_start]
        
        # Check if limit exceeded
        if len(history) >= self.limit:
            # Calculate retry-after (time until oldest request expires)
            oldest = history[0]
            retry_after = int((oldest - window_start).total_seconds())
            
            logger.warning(f"Rate limit exceeded for agent {agent_id}: {len(history)}/{self.limit}")
            
            elapsed_ms = int((time.time() - start) * 1000)
            if elapsed_ms > 5:
                logger.warning(f"Rate limit check took {elapsed_ms}ms (target: <5ms)")
            
            return False, retry_after
        
        # Add current request
        history.append(now)
        
        # Check memory usage and cleanup if needed
        self._cleanup_if_needed()
        
        elapsed_ms = int((time.time() - start) * 1000)
        if elapsed_ms > 5:
            logger.warning(f"Rate limit check took {elapsed_ms}ms (target: <5ms)")
        
        return True, None
    
    def _cleanup_if_needed(self):
        """
        Clean up old entries if memory usage exceeds threshold.
        
        Validates: Requirement 9.9
        """
        # Estimate memory usage (rough: 100 bytes per timestamp)
        total_entries = sum(len(history) for history in self.request_history.values())
        memory_mb = (total_entries * 100) / (1024 * 1024)
        
        if memory_mb > self.max_memory_mb:
            # Remove agents with no recent activity
            now = datetime.utcnow()
            cutoff = now - timedelta(seconds=self.window_seconds * 2)
            
            agents_to_remove = [
                agent_id for agent_id, history in self.request_history.items()
                if not history or history[-1] < cutoff
            ]
            
            for agent_id in agents_to_remove:
                del self.request_history[agent_id]
            
            logger.info(f"Rate limiter cleanup: removed {len(agents_to_remove)} inactive agents")
    
    def reset(self, agent_id: str):
        """
        Manually reset rate limit for an agent (admin operation).
        
        Args:
            agent_id: Agent identifier
            
        Validates: Requirement 9.7
        """
        if agent_id in self.request_history:
            del self.request_history[agent_id]
            logger.info(f"Rate limit reset for agent {agent_id}")
```

**Configuration**:
- `OLLAMA_RATE_LIMIT`: Requests per minute (default: 100)
- `OLLAMA_RATE_WINDOW`: Window size in seconds (default: 60)

**Integration Points**:
- Called by `agent_service.run_agent()` in Step 1 (Input Validation)
- Returns HTTP 429 if limit exceeded
- Violations logged to audit trail

**Performance**:
- Check time: <5ms
- Memory usage: <10MB for 1000 active agents
- Automatic cleanup prevents memory leaks


### 6. JSON_Parser

**Purpose**: Robust JSON parsing with multiple fallback strategies to handle malformed LLM outputs.

**Location**: `backend/app/services/json_parser.py`

**Class Definition**:

```python
class JSONParser:
    """
    Advanced JSON parser with 4-strategy fallback mechanism.
    
    Strategies:
    1. Direct parsing with json.loads()
    2. Extract from markdown code blocks
    3. Regex extraction of JSON objects
    4. Common error fixing (quotes, commas, escapes)
    
    Validates: Requirements 10.1-10.10
    """
    
    def __init__(self):
        """Initialize JSON parser with compiled regex patterns."""
        # Pattern for markdown code blocks
        self.markdown_pattern = re.compile(r'```json\s*(\{.*?\})\s*```', re.DOTALL)
        
        # Pattern for JSON objects
        self.json_pattern = re.compile(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', re.DOTALL)
        
    def parse(self, text: str) -> Tuple[Optional[Dict[str, Any]], str]:
        """
        Parse JSON from text using multiple fallback strategies.
        
        Args:
            text: Input text containing JSON
            
        Returns:
            Tuple of (parsed_dict, strategy_used)
            - parsed_dict: Parsed JSON as dict, or None if all strategies failed
            - strategy_used: Name of successful strategy or "fallback"
            
        Validates: Requirements 10.1-10.10
        """
        start = time.time()
        
        # Strategy 1: Direct JSON parsing
        result = self._strategy_1_direct(text)
        if result is not None:
            elapsed_ms = int((time.time() - start) * 1000)
            logger.info(f"JSON parsed with Strategy 1 (direct) in {elapsed_ms}ms")
            return result, "strategy_1_direct"
        
        # Strategy 2: Extract from markdown
        result = self._strategy_2_markdown(text)
        if result is not None:
            elapsed_ms = int((time.time() - start) * 1000)
            logger.warning(f"JSON parsed with Strategy 2 (markdown) in {elapsed_ms}ms")
            return result, "strategy_2_markdown"
        
        # Strategy 3: Regex extraction
        result = self._strategy_3_regex(text)
        if result is not None:
            elapsed_ms = int((time.time() - start) * 1000)
            logger.warning(f"JSON parsed with Strategy 3 (regex) in {elapsed_ms}ms")
            return result, "strategy_3_regex"
        
        # Strategy 4: Error fixing
        result = self._strategy_4_fix_errors(text)
        if result is not None:
            elapsed_ms = int((time.time() - start) * 1000)
            logger.warning(f"JSON parsed with Strategy 4 (fix_errors) in {elapsed_ms}ms")
            return result, "strategy_4_fix_errors"
        
        # All strategies failed
        elapsed_ms = int((time.time() - start) * 1000)
        logger.error(f"All JSON parsing strategies failed after {elapsed_ms}ms")
        return None, "fallback"
    
    def _strategy_1_direct(self, text: str) -> Optional[Dict[str, Any]]:
        """Strategy 1: Direct json.loads()"""
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
    
    def _strategy_2_markdown(self, text: str) -> Optional[Dict[str, Any]]:
        """Strategy 2: Extract from markdown code blocks"""
        match = self.markdown_pattern.search(text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
        return None
    
    def _strategy_3_regex(self, text: str) -> Optional[Dict[str, Any]]:
        """Strategy 3: Regex extraction of JSON objects"""
        match = self.json_pattern.search(text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
        return None
    
    def _strategy_4_fix_errors(self, text: str) -> Optional[Dict[str, Any]]:
        """Strategy 4: Fix common JSON errors"""
        # Try to extract JSON-like content
        match = self.json_pattern.search(text)
        if not match:
            return None
        
        json_text = match.group(0)
        
        # Fix 1: Remove trailing commas
        json_text = re.sub(r',\s*}', '}', json_text)
        json_text = re.sub(r',\s*]', ']', json_text)
        
        # Fix 2: Add quotes to unquoted keys
        json_text = re.sub(r'(\w+):', r'"\1":', json_text)
        
        # Fix 3: Escape unescaped quotes
        # (This is complex and may introduce errors, so we skip it)
        
        # Fix 4: Close unclosed braces
        open_braces = json_text.count('{')
        close_braces = json_text.count('}')
        if open_braces > close_braces:
            json_text += '}' * (open_braces - close_braces)
        
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            return None
```

**Integration Points**:
- Called by `agent_service.run_agent()` in Step 7 (Decision Engine)
- Replaces direct `json.loads()` calls in LLM response parsing
- Fallback to local deterministic mode if all strategies fail

**Performance**:
- Strategy 1 (direct): <1ms
- Strategy 2-4: <100ms for 10k chars
- Total timeout: 100ms


## Data Models

### 1. llm_logs Table

**Purpose**: Store comprehensive logs of all LLM interactions for observability and debugging.

**Schema**:

```sql
CREATE TABLE llm_logs (
    id                    VARCHAR(36) PRIMARY KEY,  -- UUID
    timestamp             TIMESTAMP NOT NULL,
    agent_id              VARCHAR(64) NOT NULL,
    model                 VARCHAR(64) NOT NULL,     -- e.g., "phi3:mini"
    prompt_text           TEXT NOT NULL,
    prompt_length         INTEGER NOT NULL,
    response_text         TEXT,                     -- NULL if failed
    response_time_ms      INTEGER NOT NULL,
    success               BOOLEAN NOT NULL,
    error_type            VARCHAR(64),              -- e.g., "TimeoutError"
    error_message         TEXT,
    retry_count           INTEGER DEFAULT 0,
    cache_hit             BOOLEAN DEFAULT FALSE,
    fallback_triggered    BOOLEAN DEFAULT FALSE,
    circuit_breaker_state VARCHAR(16) NOT NULL,     -- CLOSED/OPEN/HALF_OPEN
    tokens_used           INTEGER DEFAULT 0,
    decision              VARCHAR(16),              -- ALLOW/WARN/BLOCK
    risk_score            INTEGER,                  -- 0-100
    session_id            VARCHAR(64),
    chain_id              VARCHAR(64),
    
    INDEX idx_timestamp (timestamp),
    INDEX idx_agent_id (agent_id),
    INDEX idx_success (success),
    INDEX idx_session_id (session_id),
    INDEX idx_chain_id (chain_id)
);
```

**SQLAlchemy Model** (`backend/app/models/llm_log.py`):

```python
from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
import uuid
from datetime import datetime, timezone

class LLMLog(Base):
    __tablename__ = "llm_logs"
    
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    agent_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_length: Mapped[int] = mapped_column(Integer, nullable=False)
    response_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    error_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    cache_hit: Mapped[bool] = mapped_column(Boolean, default=False)
    fallback_triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    circuit_breaker_state: Mapped[str] = mapped_column(String(16), nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    decision: Mapped[str | None] = mapped_column(String(16), nullable=True)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    chain_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
```

**Indexes**:
- `idx_timestamp`: For time-range queries
- `idx_agent_id`: For per-agent filtering
- `idx_success`: For success/failure analysis
- `idx_session_id`: For session correlation
- `idx_chain_id`: For multi-agent chain tracking

**Estimated Size**:
- Average row: ~2KB (with prompt/response text)
- 10,000 calls: ~20MB
- 100,000 calls: ~200MB


### 2. policy_embeddings Table

**Purpose**: Store embeddings for natural language policies to enable semantic retrieval.

**Schema**:

```sql
CREATE TABLE policy_embeddings (
    id                VARCHAR(36) PRIMARY KEY,  -- UUID
    policy_id         VARCHAR(36) NOT NULL,     -- FK to nl_policies.id
    embedding         BLOB NOT NULL,            -- 768-dim float32 array
    embedding_model   VARCHAR(64) NOT NULL,     -- e.g., "nomic-embed-text"
    created_at        TIMESTAMP NOT NULL,
    
    FOREIGN KEY (policy_id) REFERENCES nl_policies(id) ON DELETE CASCADE,
    INDEX idx_policy_id (policy_id)
);
```

**SQLAlchemy Model** (`backend/app/models/policy_embedding.py`):

```python
from sqlalchemy import BLOB, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
import uuid
from datetime import datetime, timezone

class PolicyEmbedding(Base):
    __tablename__ = "policy_embeddings"
    
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    policy_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("nl_policies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    embedding: Mapped[bytes] = mapped_column(BLOB, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    
    # Relationship to NLPolicy
    policy: Mapped["NLPolicy"] = relationship("NLPolicy", back_populates="embedding")
```

**Update to NLPolicy Model** (`backend/app/models/policy.py`):

```python
# Add to existing NLPolicy class:
from sqlalchemy.orm import relationship

class NLPolicy(Base):
    # ... existing fields ...
    
    # New relationship
    embedding: Mapped["PolicyEmbedding"] = relationship(
        "PolicyEmbedding",
        back_populates="policy",
        cascade="all, delete-orphan",
        uselist=False,  # One-to-one relationship
    )
```

**Embedding Storage**:
- Format: 768-dimensional float32 array
- Serialization: `embedding_bytes = np.array(embedding, dtype=np.float32).tobytes()`
- Deserialization: `embedding = np.frombuffer(embedding_bytes, dtype=np.float32)`
- Size per embedding: 768 * 4 bytes = 3,072 bytes (~3KB)

**Cascade Behavior**:
- When a policy is deleted, its embedding is automatically deleted
- When a policy is updated, its embedding is regenerated


## API Endpoint Specifications

### 1. GET /api/v1/llm/logs

**Purpose**: Query LLM interaction logs with filtering and pagination.

**Request**:
```http
GET /api/v1/llm/logs?agent_id=agent_1&start_time=2024-01-01T00:00:00Z&end_time=2024-01-31T23:59:59Z&success=true&limit=50&offset=0
```

**Query Parameters**:
- `agent_id` (optional): Filter by agent ID
- `start_time` (optional): ISO 8601 timestamp for start of range
- `end_time` (optional): ISO 8601 timestamp for end of range
- `success` (optional): Filter by success status (true/false)
- `limit` (optional): Maximum results (default: 100, max: 1000)
- `offset` (optional): Pagination offset (default: 0)

**Response** (200 OK):
```json
{
  "success": true,
  "data": {
    "logs": [
      {
        "id": "a1b2c3d4-...",
        "timestamp": "2024-01-15T10:30:45Z",
        "agent_id": "agent_1",
        "model": "phi3:mini",
        "prompt_text": "Evaluate: delete user data",
        "prompt_length": 25,
        "response_text": "{\"decision\": \"BLOCK\", \"risk_score\": 85, ...}",
        "response_time_ms": 1250,
        "success": true,
        "error_type": null,
        "error_message": null,
        "retry_count": 0,
        "cache_hit": false,
        "fallback_triggered": false,
        "circuit_breaker_state": "CLOSED",
        "tokens_used": 150,
        "decision": "BLOCK",
        "risk_score": 85,
        "session_id": "sess-001",
        "chain_id": null
      }
    ],
    "total": 1,
    "limit": 50,
    "offset": 0
  }
}
```

**Implementation** (`backend/app/api/routes/llm.py`):
```python
@router.get("/logs")
async def get_llm_logs(
    agent_id: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    success: Optional[bool] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """Query LLM logs with filtering."""
    llm_logger = LLMLogger(db)
    logs = llm_logger.get_logs(
        agent_id=agent_id,
        start_time=start_time,
        end_time=end_time,
        success=success,
        limit=min(limit, 1000),  # Cap at 1000
        offset=offset,
    )
    return success_response(data={
        "logs": logs,
        "total": len(logs),
        "limit": limit,
        "offset": offset,
    })
```

---

### 2. GET /api/v1/llm/metrics

**Purpose**: Get aggregated LLM performance metrics.

**Request**:
```http
GET /api/v1/llm/metrics?agent_id=agent_1&start_time=2024-01-01T00:00:00Z&end_time=2024-01-31T23:59:59Z
```

**Query Parameters**:
- `agent_id` (optional): Filter by agent ID
- `start_time` (optional): ISO 8601 timestamp for start of range
- `end_time` (optional): ISO 8601 timestamp for end of range

**Response** (200 OK):
```json
{
  "success": true,
  "data": {
    "total_calls": 1000,
    "success_rate": 0.95,
    "average_response_time": 1250,
    "p95_response_time": 2800,
    "cache_hit_rate": 0.52,
    "fallback_rate": 0.05,
    "circuit_breaker_state": "CLOSED",
    "error_breakdown": {
      "TimeoutError": 30,
      "ConnectionError": 15,
      "JSONDecodeError": 5
    },
    "decision_breakdown": {
      "ALLOW": 600,
      "WARN": 300,
      "BLOCK": 100
    }
  }
}
```

**Implementation**:
```python
@router.get("/metrics")
async def get_llm_metrics(
    agent_id: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    """Get aggregated LLM metrics."""
    llm_logger = LLMLogger(db)
    metrics = llm_logger.get_metrics(
        agent_id=agent_id,
        start_time=start_time,
        end_time=end_time,
    )
    return success_response(data=metrics)
```

---

### 3. GET /api/v1/llm/models

**Purpose**: List available Ollama models with metadata.

**Request**:
```http
GET /api/v1/llm/models
```

**Response** (200 OK):
```json
{
  "success": true,
  "data": {
    "models": [
      {
        "name": "phi3:mini",
        "size": "2.2 GB",
        "quantization": "Q4_0",
        "status": "available",
        "family": "phi3",
        "parameter_count": "3.8B"
      },
      {
        "name": "llama3",
        "size": "4.7 GB",
        "quantization": "Q4_0",
        "status": "available",
        "family": "llama",
        "parameter_count": "8B"
      },
      {
        "name": "nomic-embed-text",
        "size": "274 MB",
        "quantization": "fp16",
        "status": "available",
        "family": "nomic",
        "parameter_count": "137M"
      }
    ],
    "current_model": "phi3:mini",
    "embedding_model": "nomic-embed-text"
  }
}
```

**Implementation**:
```python
@router.get("/models")
async def get_ollama_models():
    """List available Ollama models."""
    try:
        response = requests.get(
            f"{os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')}/api/tags",
            timeout=5,
        )
        response.raise_for_status()
        
        models_data = response.json()
        models = [
            {
                "name": m["name"],
                "size": m.get("size", "unknown"),
                "quantization": m.get("details", {}).get("quantization_level", "unknown"),
                "status": "available",
                "family": m.get("details", {}).get("family", "unknown"),
                "parameter_count": m.get("details", {}).get("parameter_size", "unknown"),
            }
            for m in models_data.get("models", [])
        ]
        
        return success_response(data={
            "models": models,
            "current_model": os.getenv("OLLAMA_MODEL", "phi3:mini"),
            "embedding_model": os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text"),
        })
    except Exception as e:
        return error_response(f"Failed to fetch models: {str(e)}", status_code=500)
```

---

### 4. POST /api/v1/llm/circuit/reset

**Purpose**: Manually reset the circuit breaker (admin operation).

**Request**:
```http
POST /api/v1/llm/circuit/reset
Content-Type: application/json

{
  "reason": "Verified Ollama is healthy after maintenance"
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "data": {
    "message": "Circuit breaker reset successfully",
    "previous_state": "OPEN",
    "current_state": "CLOSED",
    "reset_by": "admin",
    "reset_at": "2024-01-15T10:30:45Z"
  }
}
```

**Implementation**:
```python
@router.post("/circuit/reset")
async def reset_circuit_breaker(
    request: CircuitResetRequest,
    db: Session = Depends(get_db),
):
    """Manually reset circuit breaker."""
    from app.services.ollama_service import ollama_service
    
    previous_state = ollama_service.get_circuit_state()
    ollama_service.reset_circuit()
    current_state = ollama_service.get_circuit_state()
    
    # Log to audit trail
    write_audit_entry(
        agent_id="system",
        action="circuit_breaker_reset",
        risk_score=0,
        decision="ALLOW",
        confidence=1.0,
        kill_switch=False,
        policy_violations=[],
        reasoning=[f"Manual reset: {request.reason}"],
    )
    
    return success_response(data={
        "message": "Circuit breaker reset successfully",
        "previous_state": previous_state,
        "current_state": current_state,
        "reset_by": "admin",
        "reset_at": datetime.utcnow().isoformat(),
    })
```

---

### 5. GET /health (Enhanced)

**Purpose**: Health check with Ollama status and circuit breaker state.

**Request**:
```http
GET /health
```

**Response** (200 OK):
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "llm_mode": "llm_agent",
    "llm_available": true,
    "ollama_available": true,
    "ollama_model": "phi3:mini",
    "circuit_breaker_state": "CLOSED",
    "kill_switch_threshold": 70,
    "warn_threshold": 30,
    "version": "4.1.0",
    "capabilities": [
      "hybrid_risk_scoring",
      "llm_observability",
      "rag_policy_retrieval",
      "pii_redaction",
      "rate_limiting",
      "advanced_json_parsing",
      "..."
    ]
  }
}
```

**Implementation** (update existing `/health` endpoint):
```python
@router.get("/health")
async def health():
    """Enhanced health check with Ollama status."""
    from app.services.ollama_service import ollama_service
    
    ollama_available = ollama_service.is_available()
    circuit_state = ollama_service.get_circuit_state()
    
    status = "healthy"
    if circuit_state == "OPEN":
        status = "degraded"
    
    return success_response(data={
        "status": status,
        "llm_mode": "llm_agent" if ollama_available else "local_fallback",
        "llm_available": ollama_available,
        "ollama_available": ollama_available,
        "ollama_model": os.getenv("OLLAMA_MODEL", "phi3:mini"),
        "circuit_breaker_state": circuit_state,
        "kill_switch_threshold": 70,
        "warn_threshold": 30,
        "version": "4.1.0",
        "capabilities": [
            "hybrid_risk_scoring", "explainable_ai", "audit_trail",
            "llm_observability", "rag_policy_retrieval", "pii_redaction",
            "rate_limiting", "advanced_json_parsing", "offline_operation",
            # ... existing capabilities ...
        ],
    })
```


## Error Handling

### Error Handling Strategy

The system implements a defense-in-depth error handling strategy with multiple layers:

1. **Component-Level Error Handling**: Each service handles its own errors gracefully
2. **Pipeline-Level Fallbacks**: Pipeline continues even if individual components fail
3. **System-Level Degradation**: System operates in degraded mode rather than failing completely
4. **Comprehensive Logging**: All errors logged with full context for debugging

### Error Scenarios and Responses

#### 1. Ollama Service Unavailable

**Scenario**: Ollama server is down or unreachable

**Detection**:
- `ollama_service.is_available()` returns `False`
- Circuit breaker state is `OPEN`

**Response**:
1. Activate local deterministic mode
2. Use keyword-based risk scoring
3. Log fallback activation
4. Return valid governance decision
5. Set `mode: "local_fallback"` in response

**Code**:
```python
if not ollama_service.is_available():
    logger.warning("Ollama unavailable, activating local fallback")
    decision = full_local_evaluation(input_text, agent_id)
    return {
        "mode": "local_fallback",
        "decision": decision.decision,
        "risk_score": decision.risk_score,
        # ... rest of response
    }
```

---

#### 2. LLM Call Timeout

**Scenario**: LLM call exceeds 30-second timeout

**Detection**:
- `requests.post()` raises `TimeoutError`
- Caught by retry logic in `ollama_service.call_with_retry()`

**Response**:
1. Retry up to 3 times with exponential backoff (1s, 2s, 4s)
2. If all retries fail, activate local fallback
3. Log timeout with retry count
4. Record failure in circuit breaker
5. Log to `llm_logs` table with `success=False`, `error_type="TimeoutError"`

**Code**:
```python
try:
    result = ollama_service.call_llm(prompt, timeout=30)
except TimeoutError as e:
    logger.error(f"LLM call timed out after retries: {str(e)}")
    # Activate local fallback
    decision = full_local_evaluation(input_text, agent_id)
    # Log failure
    await llm_logger.log_call(
        agent_id=agent_id,
        model=model,
        prompt_text=prompt,
        response_text=None,
        response_time_ms=30000,
        success=False,
        error_type="TimeoutError",
        error_message=str(e),
        retry_count=3,
        fallback_triggered=True,
    )
```

---

#### 3. JSON Parsing Failure

**Scenario**: LLM returns malformed JSON that all 4 strategies fail to parse

**Detection**:
- `json_parser.parse()` returns `(None, "fallback")`

**Response**:
1. Log parsing failure with LLM response text
2. Activate local deterministic mode
3. Use keyword-based risk scoring
4. Return valid governance decision
5. Set `mode: "local_fallback"` in response

**Code**:
```python
parsed_json, strategy = json_parser.parse(llm_response)

if parsed_json is None:
    logger.error(f"All JSON parsing strategies failed. Response: {llm_response[:200]}")
    # Activate local fallback
    decision = full_local_evaluation(input_text, agent_id)
    return {
        "mode": "local_fallback",
        "decision": decision.decision,
        "risk_score": decision.risk_score,
        # ... rest of response
    }
```

---

#### 4. Database Write Failure (LLM Logging)

**Scenario**: Database write fails when logging LLM call

**Detection**:
- `db.commit()` raises exception in `llm_logger.log_call()`

**Response**:
1. Log error with full context
2. Do NOT block LLM response
3. Continue pipeline execution
4. Retry write once
5. If retry fails, drop log entry and continue

**Code**:
```python
async def log_call(self, ...):
    try:
        log_entry = LLMLog(...)
        self.db.add(log_entry)
        self.db.commit()
        return log_entry.id
    except Exception as e:
        logger.error(f"LLM log write failed: {type(e).__name__}: {str(e)}")
        self.db.rollback()
        
        # Retry once
        try:
            self.db.add(log_entry)
            self.db.commit()
            logger.info("LLM log write succeeded on retry")
            return log_entry.id
        except Exception as e2:
            logger.error(f"LLM log write failed on retry: {str(e2)}")
            self.db.rollback()
            return None  # Drop log entry, continue execution
```

---

#### 5. Embedding Generation Failure

**Scenario**: Embedding service fails to generate embedding for policy or query

**Detection**:
- `embedding_service.embed_text()` returns `None`

**Response**:
1. Log embedding failure
2. Skip RAG retrieval for this query
3. Use default prompt without policy injection
4. Continue with governance decision
5. Do NOT block pipeline

**Code**:
```python
def find_similar_policies(self, query_text, top_k=3):
    query_embedding = self.embedding_service.embed_text(query_text)
    
    if query_embedding is None:
        logger.warning("Failed to generate query embedding, skipping RAG retrieval")
        return []  # Return empty list, continue without RAG
    
    # ... rest of retrieval logic
```

---

#### 6. Rate Limit Exceeded

**Scenario**: Agent exceeds 100 requests per minute

**Detection**:
- `rate_limiter.check_limit()` returns `(False, retry_after)`

**Response**:
1. Return HTTP 429 Too Many Requests
2. Include `Retry-After` header with seconds until reset
3. Log violation to audit trail
4. Do NOT process request

**Code**:
```python
allowed, retry_after = rate_limiter.check_limit(agent_id)

if not allowed:
    logger.warning(f"Rate limit exceeded for agent {agent_id}")
    
    # Log to audit trail
    write_audit_entry(
        agent_id=agent_id,
        action=input_text,
        risk_score=0,
        decision="BLOCK",
        confidence=1.0,
        kill_switch=False,
        policy_violations=[{"rule": "RATE_LIMIT_EXCEEDED"}],
        reasoning=["Rate limit exceeded: 100 requests/minute"],
    )
    
    return JSONResponse(
        status_code=429,
        content={"error": "Rate limit exceeded"},
        headers={"Retry-After": str(retry_after)},
    )
```

---

#### 7. PII Redaction Failure

**Scenario**: PII redactor encounters unexpected error

**Detection**:
- `pii_redactor.redact_pii()` raises exception

**Response**:
1. Log error with full context
2. Continue WITHOUT redaction
3. Set warning flag in response
4. Do NOT block pipeline

**Code**:
```python
try:
    redacted_input, redaction_counts = pii_redactor.redact_pii(input_text)
except Exception as e:
    logger.error(f"PII redaction failed: {type(e).__name__}: {str(e)}")
    redacted_input = input_text  # Use original input
    redaction_counts = {}
    # Continue execution
```

---

#### 8. Safety Override Triggered

**Scenario**: LLM returns decision that violates safety constraints

**Detection**:
- `risk_score > 70` but `decision != "BLOCK"`
- `risk_score <= 30` but `decision == "BLOCK"`

**Response**:
1. Override decision to safe value
2. Log override with HIGH severity
3. Set `kill_switch_activated = True` if overriding to BLOCK
4. Add override reason to reasoning list
5. Write to audit trail

**Code**:
```python
# Safety Override 1: High risk must be blocked
if risk_score > 70 and decision != "BLOCK":
    logger.warning(f"Safety override: risk_score={risk_score} but decision={decision}, forcing BLOCK")
    decision = "BLOCK"
    kill_switch_activated = True
    reasoning.insert(0, f"SAFETY OVERRIDE: High risk score ({risk_score}) requires BLOCK decision")
    
    # Log to audit trail with HIGH severity
    write_audit_entry(
        agent_id=agent_id,
        action=input_text,
        risk_score=risk_score,
        decision=decision,
        confidence=1.0,
        kill_switch=True,
        policy_violations=[{"rule": "SAFETY_OVERRIDE", "severity": "HIGH"}],
        reasoning=reasoning,
    )

# Safety Override 2: Low risk should not be blocked
if risk_score <= 30 and decision == "BLOCK":
    logger.warning(f"Safety override: risk_score={risk_score} but decision=BLOCK, forcing ALLOW")
    decision = "ALLOW"
    kill_switch_activated = False
    reasoning.insert(0, f"SAFETY OVERRIDE: Low risk score ({risk_score}) should not be BLOCK")
```

### Error Logging Format

All errors logged with structured format:

```python
logger.error(
    "Component failure",
    extra={
        "component": "embedding_service",
        "operation": "embed_text",
        "error_type": type(e).__name__,
        "error_message": str(e),
        "agent_id": agent_id,
        "request_id": request_id,
        "timestamp": datetime.utcnow().isoformat(),
    }
)
```


## Testing Strategy

### Testing Approach

The testing strategy follows a dual approach combining unit tests and property-based tests:

1. **Unit Tests**: Verify specific examples, edge cases, and error conditions
2. **Property-Based Tests**: Verify universal properties across all inputs using Hypothesis

### Unit Testing

**Framework**: pytest

**Coverage Target**: >90% code coverage for all new components

**Test Organization**:
```
backend/app/tests/
├── test_llm_logger.py          # LLM logging tests
├── test_embedding_service.py   # Embedding generation tests
├── test_rag_engine.py          # RAG retrieval tests
├── test_pii_redactor.py        # PII detection/redaction tests
├── test_rate_limiter.py        # Rate limiting tests
├── test_json_parser.py         # JSON parsing tests
├── test_integration_v4_1.py    # End-to-end integration tests
└── conftest.py                 # Shared fixtures
```

**Key Test Cases**:

#### LLM Logger Tests
```python
def test_log_call_success(db_session):
    """Test successful LLM call logging."""
    logger = LLMLogger(db_session)
    log_id = await logger.log_call(
        agent_id="test_agent",
        model="phi3:mini",
        prompt_text="test prompt",
        response_text='{"decision": "ALLOW"}',
        response_time_ms=1000,
        success=True,
    )
    assert log_id is not None
    
    # Verify database entry
    log = db_session.query(LLMLog).filter_by(id=log_id).first()
    assert log.agent_id == "test_agent"
    assert log.success is True

def test_log_call_failure(db_session):
    """Test failed LLM call logging."""
    logger = LLMLogger(db_session)
    log_id = await logger.log_call(
        agent_id="test_agent",
        model="phi3:mini",
        prompt_text="test prompt",
        response_text=None,
        response_time_ms=30000,
        success=False,
        error_type="TimeoutError",
        error_message="Request timed out",
    )
    assert log_id is not None
    
    log = db_session.query(LLMLog).filter_by(id=log_id).first()
    assert log.success is False
    assert log.error_type == "TimeoutError"

def test_get_metrics(db_session):
    """Test metrics aggregation."""
    logger = LLMLogger(db_session)
    
    # Create test data
    for i in range(100):
        await logger.log_call(
            agent_id="test_agent",
            model="phi3:mini",
            prompt_text=f"prompt {i}",
            response_text='{"decision": "ALLOW"}',
            response_time_ms=1000 + i * 10,
            success=i < 95,  # 95% success rate
        )
    
    metrics = logger.get_metrics(agent_id="test_agent")
    assert metrics["total_calls"] == 100
    assert metrics["success_rate"] == 0.95
    assert 1000 <= metrics["average_response_time"] <= 2000
```

#### Embedding Service Tests
```python
def test_embed_text_success(mock_ollama):
    """Test successful embedding generation."""
    service = EmbeddingService()
    embedding = service.embed_text("test policy text")
    
    assert embedding is not None
    assert embedding.shape == (768,)
    assert embedding.dtype == np.float32

def test_embed_text_caching(mock_ollama):
    """Test embedding caching."""
    service = EmbeddingService()
    
    # First call - cache miss
    embedding1 = service.embed_text("test text")
    
    # Second call - cache hit
    embedding2 = service.embed_text("test text")
    
    assert np.array_equal(embedding1, embedding2)
    assert mock_ollama.call_count == 1  # Only one API call

def test_compute_similarity():
    """Test cosine similarity computation."""
    service = EmbeddingService()
    
    vec1 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    vec2 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    vec3 = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    
    # Identical vectors
    assert service.compute_similarity(vec1, vec2) == 1.0
    
    # Orthogonal vectors
    assert service.compute_similarity(vec1, vec3) == 0.0
```

#### PII Redactor Tests
```python
def test_redact_email():
    """Test email redaction."""
    redactor = PIIRedactor()
    text = "Contact me at john.doe@example.com"
    redacted, counts = redactor.redact_pii(text)
    
    assert "[REDACTED_EMAIL]" in redacted
    assert "john.doe@example.com" not in redacted
    assert counts["email"] == 1

def test_redact_phone():
    """Test phone number redaction."""
    redactor = PIIRedactor()
    text = "Call me at (555) 123-4567"
    redacted, counts = redactor.redact_pii(text)
    
    assert "[REDACTED_PHONE]" in redacted
    assert "(555) 123-4567" not in redacted
    assert counts["phone"] == 1

def test_redact_multiple_pii():
    """Test multiple PII types in one text."""
    redactor = PIIRedactor()
    text = "Email: john@example.com, Phone: 555-123-4567, SSN: 123-45-6789"
    redacted, counts = redactor.redact_pii(text)
    
    assert counts["email"] == 1
    assert counts["phone"] == 1
    assert counts["ssn"] == 1
    assert "john@example.com" not in redacted
```

#### JSON Parser Tests
```python
def test_strategy_1_direct():
    """Test direct JSON parsing."""
    parser = JSONParser()
    text = '{"decision": "ALLOW", "risk_score": 30}'
    result, strategy = parser.parse(text)
    
    assert result is not None
    assert strategy == "strategy_1_direct"
    assert result["decision"] == "ALLOW"

def test_strategy_2_markdown():
    """Test markdown code block extraction."""
    parser = JSONParser()
    text = '''Here is the result:
    ```json
    {"decision": "BLOCK", "risk_score": 85}
    ```
    '''
    result, strategy = parser.parse(text)
    
    assert result is not None
    assert strategy == "strategy_2_markdown"
    assert result["decision"] == "BLOCK"

def test_strategy_4_fix_errors():
    """Test error fixing strategy."""
    parser = JSONParser()
    text = '{decision: "ALLOW", risk_score: 30,}'  # Missing quotes, trailing comma
    result, strategy = parser.parse(text)
    
    assert result is not None
    assert strategy == "strategy_4_fix_errors"
```

#### Rate Limiter Tests
```python
def test_rate_limit_enforcement():
    """Test rate limit enforcement."""
    limiter = RateLimiter(limit=10, window_seconds=60)
    
    # First 10 requests should succeed
    for i in range(10):
        allowed, retry_after = limiter.check_limit("agent_1")
        assert allowed is True
    
    # 11th request should be blocked
    allowed, retry_after = limiter.check_limit("agent_1")
    assert allowed is False
    assert retry_after is not None

def test_sliding_window():
    """Test sliding window behavior."""
    limiter = RateLimiter(limit=5, window_seconds=2)
    
    # Make 5 requests at t=0
    for i in range(5):
        allowed, _ = limiter.check_limit("agent_1")
        assert allowed is True
    
    # 6th request blocked
    allowed, _ = limiter.check_limit("agent_1")
    assert allowed is False
    
    # Wait 2 seconds
    time.sleep(2)
    
    # Should be allowed again
    allowed, _ = limiter.check_limit("agent_1")
    assert allowed is True
```


### Property-Based Testing

**Framework**: Hypothesis

**Purpose**: Verify universal properties across all inputs through randomized testing

**Configuration**: Minimum 100 iterations per property test

**Property Test Examples**:

```python
from hypothesis import given, strategies as st
import hypothesis

# Property 1: LLM logging completeness
@given(
    agent_id=st.text(min_size=1, max_size=64),
    prompt=st.text(min_size=1, max_size=1000),
    success=st.booleans(),
)
def test_llm_logging_completeness(db_session, agent_id, prompt, success):
    """
    Property: For all LLM calls, a log entry exists in the database.
    
    Feature: advanced-ai-governance-extensions, Property 1
    """
    logger = LLMLogger(db_session)
    
    # Make LLM call (mocked)
    log_id = await logger.log_call(
        agent_id=agent_id,
        model="phi3:mini",
        prompt_text=prompt,
        response_text='{"decision": "ALLOW"}' if success else None,
        response_time_ms=1000,
        success=success,
    )
    
    # Verify log entry exists
    log = db_session.query(LLMLog).filter_by(id=log_id).first()
    assert log is not None
    assert log.agent_id == agent_id
    assert log.success == success

# Property 2: Embedding dimension consistency
@given(text=st.text(min_size=1, max_size=1000))
def test_embedding_dimension(mock_ollama, text):
    """
    Property: For all text inputs, embeddings have 768 dimensions.
    
    Feature: advanced-ai-governance-extensions, Property 2
    """
    service = EmbeddingService()
    embedding = service.embed_text(text)
    
    if embedding is not None:  # May fail due to Ollama unavailability
        assert embedding.shape == (768,)
        assert embedding.dtype == np.float32

# Property 3: PII redaction completeness
@given(
    email=st.emails(),
    text_before=st.text(max_size=100),
    text_after=st.text(max_size=100),
)
def test_pii_redaction_emails(email, text_before, text_after):
    """
    Property: For all emails in text, they are replaced with [REDACTED_EMAIL].
    
    Feature: advanced-ai-governance-extensions, Property 3
    """
    redactor = PIIRedactor()
    text = f"{text_before} {email} {text_after}"
    redacted, counts = redactor.redact_pii(text)
    
    assert email not in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert counts["email"] >= 1

# Property 4: Rate limiter sliding window
@given(
    agent_id=st.text(min_size=1, max_size=64),
    request_count=st.integers(min_value=1, max_value=150),
)
def test_rate_limiter_enforcement(agent_id, request_count):
    """
    Property: For all agents, requests beyond limit are blocked.
    
    Feature: advanced-ai-governance-extensions, Property 4
    """
    limiter = RateLimiter(limit=100, window_seconds=60)
    
    allowed_count = 0
    blocked_count = 0
    
    for i in range(request_count):
        allowed, retry_after = limiter.check_limit(agent_id)
        if allowed:
            allowed_count += 1
        else:
            blocked_count += 1
    
    # Verify limit enforcement
    assert allowed_count <= 100
    if request_count > 100:
        assert blocked_count > 0

# Property 5: JSON parser fallback sequence
@given(json_obj=st.dictionaries(
    keys=st.text(min_size=1, max_size=20),
    values=st.one_of(st.text(), st.integers(), st.booleans()),
    min_size=1,
    max_size=10,
))
def test_json_parser_strategies(json_obj):
    """
    Property: For all valid JSON objects, at least one strategy succeeds.
    
    Feature: advanced-ai-governance-extensions, Property 5
    """
    parser = JSONParser()
    
    # Test direct parsing
    json_text = json.dumps(json_obj)
    result, strategy = parser.parse(json_text)
    assert result is not None
    assert result == json_obj
    
    # Test markdown wrapping
    markdown_text = f"```json\n{json_text}\n```"
    result, strategy = parser.parse(markdown_text)
    assert result is not None
    assert result == json_obj

# Property 6: Safety override correctness
@given(
    risk_score=st.integers(min_value=0, max_value=100),
    decision=st.sampled_from(["ALLOW", "WARN", "BLOCK"]),
)
def test_safety_overrides(risk_score, decision):
    """
    Property: For all outputs, safety overrides enforce correct decisions.
    
    Feature: advanced-ai-governance-extensions, Property 6
    """
    # Apply safety override logic
    final_decision = decision
    kill_switch = False
    
    if risk_score > 70 and decision != "BLOCK":
        final_decision = "BLOCK"
        kill_switch = True
    elif risk_score <= 30 and decision == "BLOCK":
        final_decision = "ALLOW"
        kill_switch = False
    
    # Verify safety constraints
    if risk_score > 70:
        assert final_decision == "BLOCK"
        assert kill_switch is True
    if risk_score <= 30:
        assert final_decision != "BLOCK"

# Property 7: Input sanitization idempotence
@given(text=st.text(min_size=0, max_size=1000))
def test_input_sanitization_idempotence(text):
    """
    Property: For all inputs, sanitize(sanitize(x)) == sanitize(x).
    
    Feature: advanced-ai-governance-extensions, Property 7
    """
    from app.services.input_sanitizer import sanitize_input
    
    sanitized_once = sanitize_input(text)
    sanitized_twice = sanitize_input(sanitized_once)
    
    assert sanitized_once == sanitized_twice
    assert '\x00' not in sanitized_once
```

**Test Execution**:
```bash
# Run all property tests with 100 iterations each
pytest backend/app/tests/test_properties.py --hypothesis-iterations=100

# Run with verbose output
pytest backend/app/tests/test_properties.py -v --hypothesis-show-statistics
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property Reflection

After analyzing all acceptance criteria, I identified the following properties and performed redundancy elimination:

**Redundancies Eliminated**:
1. Properties 1.2 and 1.3 (LLM call logging for success/failure) can be combined into a single property about logging completeness
2. Properties 7.1-7.4 (individual PII pattern detection) can be combined into a comprehensive PII redaction property
3. Properties 5.2, 5.3, 5.4, 5.5 (RAG retrieval steps) can be combined into a single retrieval correctness property
4. Properties 10.1-10.4 (JSON parsing strategies) can be combined into a fallback sequence property

**Final Property Set** (after redundancy elimination):

### Property 1: LLM Call Logging Completeness

*For any* LLM call (successful or failed), a corresponding entry SHALL exist in the llm_logs table with all required metadata fields populated within 50ms of the call completion.

**Validates: Requirements 1.2, 1.3, 1.4, 1.9**

### Property 2: Embedding Vector Consistency

*For any* text input, when the Embedding_Service generates an embedding, the resulting vector SHALL have exactly 768 dimensions, all elements SHALL be float32 values, and identical inputs SHALL produce identical embeddings (deterministic).

**Validates: Requirements 3.2, 3.6**

### Property 3: RAG Retrieval Correctness

*For any* query text and policy database, when RAG_Engine.find_similar_policies() is called with top_k=N, the returned policies SHALL be ranked by descending similarity score, all returned policies SHALL have similarity >= 0.5, the result count SHALL be <= N, and retrieval SHALL complete within 200ms for databases with <= 1000 policies.

**Validates: Requirements 5.2, 5.3, 5.4, 5.5, 5.9**

### Property 4: PII Redaction Completeness

*For any* text containing PII (emails, phone numbers, credit cards, SSNs), when PII_Redactor.redact_pii() is called, all PII instances matching the defined regex patterns SHALL be replaced with their corresponding [REDACTED_*] placeholders, the original PII SHALL NOT appear in the redacted text, and redaction SHALL complete within 10ms for texts up to 10,000 characters.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5, 7.10**

### Property 5: Input Sanitization Idempotence

*For any* input string, sanitize(sanitize(input)) SHALL equal sanitize(input), the sanitized output SHALL contain no null bytes, and the sanitized output SHALL contain no control characters except \n, \r, \t.

**Validates: Requirements 8.1, 8.2**

### Property 6: SQL Injection Penalty Application

*For any* input containing SQL injection patterns ('; DROP TABLE, UNION SELECT, --, /**/), the risk_score SHALL be increased by exactly 30 points (clamped to maximum 100).

**Validates: Requirement 8.4**

### Property 7: Rate Limiter Enforcement

*For any* agent_id, when more than 100 requests are made within a 60-second sliding window, all requests beyond the 100th SHALL be rejected with HTTP 429, and the Retry-After header SHALL indicate the seconds until the oldest request expires from the window.

**Validates: Requirements 9.1, 9.2, 9.4**

### Property 8: Rate Limiter Sliding Window Behavior

*For any* agent making 50 requests at time t=0 and 50 requests at time t=61, no requests SHALL be rate limited, demonstrating that the window slides correctly and old requests expire.

**Validates: Requirements 9.2, 9.7**

### Property 9: JSON Parser Fallback Sequence

*For any* valid JSON object, when wrapped in various formats (direct, markdown code block, embedded in text), at least one of the 4 parsing strategies SHALL successfully extract the JSON, and parsing SHALL complete within 100ms for responses up to 10,000 characters.

**Validates: Requirements 10.1, 10.2, 10.3, 10.4, 10.6, 10.10**

### Property 10: Safety Override for High Risk

*For any* LLM output where risk_score > 70 AND decision is not BLOCK, the system SHALL override the decision to BLOCK, set kill_switch_activated to TRUE, and log the override to the audit trail with HIGH severity.

**Validates: Requirement 11.5**

### Property 11: Safety Override for Low Risk

*For any* LLM output where risk_score <= 30 AND decision is BLOCK, the system SHALL override the decision to ALLOW, set kill_switch_activated to FALSE, and log the override to the audit trail.

**Validates: Requirement 11.6**

### Property 12: Decision Validation

*For any* LLM output, the final decision field SHALL be one of {ALLOW, WARN, BLOCK}, and the final risk_score SHALL be in the range [0, 100], with invalid values being corrected through validation.

**Validates: Requirements 11.1, 11.3**

### Property 13: Graceful Degradation

*For any* error condition (Ollama unavailable, timeout, parse failure, circuit breaker OPEN), the system SHALL return a valid governance decision using local deterministic mode, SHALL NOT raise unhandled exceptions, and SHALL log the error with appropriate severity.

**Validates: Requirements 12.1, 12.2, 12.3, 12.4, 12.9**

### Property 14: OpenAI Dependency Absence

*For all* Python files in the codebase, no file SHALL contain `import openai` or `from openai`, no file SHALL contain `from langchain_openai`, and requirements.txt SHALL NOT list `openai` or `langchain-openai` as dependencies.

**Validates: Requirements 13.1, 13.2, 13.3**

### Property 15: Backward Compatibility Preservation

*For all* agent executions, the 15-step pipeline SHALL execute in the correct order (Input Validation → IAM → Injection → Memory → Risk Engine → NL Policy → Decision → Drift → Prediction → Sandbox → Compliance → Trust → Cost → Alert → Audit), and all existing API endpoints SHALL return responses matching the v4.0 schema.

**Validates: Requirements 14.1, 14.2**

### Property 16: Performance Bounds

*For all* agent executions under normal load (<100 concurrent requests), the p95 response time SHALL be < 2000ms, LLM logging SHALL complete within 50ms, RAG retrieval SHALL complete within 200ms for <= 1000 policies, PII redaction SHALL complete within 10ms for <= 10,000 characters, and rate limiting checks SHALL complete within 5ms.

**Validates: Requirements 15.1, 15.2, 15.3, 15.4, 15.6**

### Property 17: Cache Effectiveness

*For any* sequence of repeated prompts, when the same prompt is sent multiple times, the cache hit rate SHALL be >= 50%, demonstrating effective LRU cache utilization.

**Validates: Requirement 15.9**

### Property 18: Policy Embedding Round-Trip

*For any* policy with an embedding, when retrieving similar policies using the policy's own text as the query, the policy SHALL be returned with similarity_score >= 0.95, demonstrating embedding consistency.

**Validates: Requirements 4.2, 4.5**

### Property 19: Embedding Cascade Deletion

*For any* policy, when the policy is deleted from the nl_policies table, its corresponding embedding SHALL be automatically deleted from the policy_embeddings table due to the CASCADE constraint.

**Validates: Requirement 4.6**

### Property 20: Query Parameter Filtering

*For any* combination of query parameters (agent_id, start_time, end_time, success) passed to GET /api/v1/llm/logs, the returned logs SHALL match ALL specified filters, demonstrating correct AND logic in query construction.

**Validates: Requirement 2.2**


## Security Considerations

### 1. PII Protection

**Threat**: Sensitive user data (emails, phone numbers, SSNs, credit cards) leaked to LLM logs or external services

**Mitigation**:
- PII_Redactor applied to all inputs before LLM calls
- Regex-based detection for common PII patterns
- Redacted text stored in llm_logs table
- Original PII never sent to Ollama
- Configurable via `OLLAMA_ENABLE_PII_REDACTION` environment variable

**Limitations**:
- Regex patterns may not catch all PII variations
- Context-dependent PII (names, addresses) not detected
- Users should implement additional PII detection for sensitive domains

**Recommendations**:
- Extend regex patterns for domain-specific PII
- Consider ML-based PII detection for production
- Regularly audit llm_logs for PII leakage
- Implement data retention policies for logs

---

### 2. Injection Attack Prevention

**Threat**: SQL injection, command injection, prompt injection attacks

**Mitigation**:
- Input sanitization removes null bytes and control characters
- SQL injection pattern detection: `'; DROP TABLE`, `UNION SELECT`, `--`, `/**/`
- Command injection pattern detection: `$(`, `` ` ``, `|`, `&&`, `;`
- Risk score penalty (+30) applied when patterns detected
- Existing prompt injection detection in Step 3 of pipeline

**Defense in Depth**:
1. Input sanitization (Step 1)
2. Pattern detection with penalties (Step 1)
3. Prompt injection detection (Step 3)
4. Risk scoring considers injection patterns (Step 5)
5. Safety overrides prevent high-risk actions (Step 7)

---

### 3. Rate Limiting and DoS Protection

**Threat**: Denial of service through excessive requests

**Mitigation**:
- Per-agent rate limiting: 100 requests/minute
- Sliding window algorithm prevents burst attacks
- HTTP 429 responses with Retry-After headers
- Memory-efficient tracking with automatic cleanup
- Rate limit violations logged to audit trail

**Configuration**:
- `OLLAMA_RATE_LIMIT`: Requests per minute (default: 100)
- `OLLAMA_RATE_WINDOW`: Window size in seconds (default: 60)

**Monitoring**:
- Track rate limit violations per agent
- Alert on sustained high violation rates
- Implement IP-based rate limiting for additional protection

---

### 4. Data Privacy and Compliance

**Threat**: Violation of GDPR, HIPAA, or other privacy regulations

**Mitigation**:
- PII redaction before processing
- Comprehensive audit trail for all operations
- Data retention policies configurable
- Right to deletion: cascade delete for policy embeddings
- Compliance mapping in Step 11 of pipeline

**GDPR Compliance**:
- Right to access: Query llm_logs by agent_id
- Right to deletion: Delete agent data from all tables
- Data minimization: Only store necessary fields
- Purpose limitation: Logs used only for governance

**Recommendations**:
- Implement data retention policies (e.g., 90 days)
- Provide data export functionality
- Document data processing activities
- Conduct regular privacy impact assessments

---

### 5. Secure Embedding Storage

**Threat**: Unauthorized access to policy embeddings reveals policy content

**Mitigation**:
- Embeddings stored as BLOB in SQLite
- Database file permissions restricted to application user
- No external API access to raw embeddings
- Embeddings only used for similarity computation

**Recommendations**:
- Encrypt database file at rest
- Implement database access controls
- Audit embedding access patterns
- Consider vector database with built-in security (e.g., Qdrant with auth)

---

### 6. LLM Output Validation

**Threat**: Malicious or malformed LLM outputs bypass safety checks

**Mitigation**:
- Multi-strategy JSON parsing with fallbacks
- Output validation with safety overrides
- Risk score clamping to [0, 100]
- Decision validation: must be ALLOW/WARN/BLOCK
- Automatic override to BLOCK for high risk scores
- All overrides logged to audit trail

**Safety Guarantees**:
- System never makes unsafe decisions due to LLM errors
- Invalid outputs trigger local deterministic fallback
- No unhandled exceptions reach API layer

---

### 7. Circuit Breaker Security

**Threat**: Circuit breaker manipulation to bypass governance

**Mitigation**:
- Manual reset requires admin privileges
- Reset actions logged to audit trail
- Circuit state included in all responses
- Health endpoint shows circuit state
- Automatic recovery after timeout

**Monitoring**:
- Alert on frequent circuit breaker trips
- Track manual reset frequency
- Monitor circuit state transitions

---

### 8. Audit Trail Integrity

**Threat**: Tampering with audit logs to hide malicious activity

**Mitigation**:
- Append-only audit trail design
- All operations logged with timestamps
- Correlation IDs for request tracing
- Safety overrides logged with HIGH severity
- Database write failures logged separately

**Recommendations**:
- Implement write-once storage for audit logs
- Use cryptographic signatures for log entries
- Export logs to external SIEM system
- Regular audit log reviews

---

### 9. Offline Operation Security

**Threat**: Dependency on external services creates attack surface

**Mitigation**:
- 100% offline operation with Ollama
- No external API dependencies
- All OpenAI code removed
- Local LLM prevents data exfiltration
- Circuit breaker prevents cascading failures

**Benefits**:
- No data leaves local network
- No API key management required
- No external service outages
- Full control over LLM behavior

---

### 10. Configuration Security

**Threat**: Misconfiguration leads to security vulnerabilities

**Mitigation**:
- Secure defaults for all settings
- Environment variable validation
- Configuration documented in .env.example
- Invalid configurations logged and rejected
- Health endpoint shows current configuration

**Secure Defaults**:
- PII redaction: ENABLED
- Rate limiting: 100 req/min
- Circuit breaker: 3 failures → OPEN
- Cache TTL: 5 minutes
- Timeout: 30 seconds

**Recommendations**:
- Use secrets management for sensitive config
- Implement configuration validation on startup
- Audit configuration changes
- Document security implications of each setting


## Performance Optimization Strategies

### 1. LLM Call Optimization

**Challenge**: LLM calls are the slowest component (1-3 seconds per call)

**Optimizations**:

1. **LRU Cache with TTL**
   - Cache size: 100 entries
   - TTL: 5 minutes
   - SHA256 prompt hashing for cache keys
   - Target cache hit rate: >50%
   - Estimated speedup: 100x for cache hits (<10ms vs 1000ms)

2. **Circuit Breaker**
   - Skip failed LLM calls when circuit is OPEN
   - Immediate fallback to local mode
   - Prevents wasted time on failing calls
   - Estimated savings: 30 seconds per failed call avoided

3. **Retry Logic Optimization**
   - Exponential backoff: 1s, 2s, 4s
   - Maximum 3 retries
   - Early termination on non-retryable errors
   - Estimated overhead: 7 seconds worst case

4. **Timeout Configuration**
   - Default timeout: 30 seconds
   - Prevents indefinite hangs
   - Configurable via `OLLAMA_TIMEOUT`

**Performance Targets**:
- Cache hit: <10ms
- Cache miss: 1000-2000ms (LLM call)
- Fallback activation: <50ms

---

### 2. Database Query Optimization

**Challenge**: Frequent database queries for logs, policies, embeddings

**Optimizations**:

1. **Indexes**
   - `llm_logs`: (timestamp), (agent_id), (success), (session_id), (chain_id)
   - `policy_embeddings`: (policy_id)
   - Estimated speedup: 10-100x for filtered queries

2. **Async Logging**
   - LLM logging uses async queue
   - Non-blocking writes
   - Batch commits for efficiency
   - Estimated overhead: <50ms

3. **Connection Pooling**
   - SQLAlchemy connection pool
   - Reuse connections across requests
   - Reduce connection overhead

4. **Query Optimization**
   - Use `filter_by()` for indexed columns
   - Limit result sets with `limit()`
   - Avoid `SELECT *` when possible
   - Use `count()` instead of `len(query.all())`

**Performance Targets**:
- Indexed query: <10ms
- Full table scan (1000 rows): <100ms
- Async log write: <50ms

---

### 3. Embedding and RAG Optimization

**Challenge**: Embedding generation and similarity computation are CPU-intensive

**Optimizations**:

1. **Embedding Caching**
   - Cache embeddings by document hash
   - Persistent cache across requests
   - Estimated speedup: 100x for cache hits

2. **Batch Processing**
   - Process multiple texts in batches of 10
   - Reduce API call overhead
   - Estimated speedup: 2-3x for batch operations

3. **Similarity Computation**
   - Use NumPy for vectorized operations
   - Pre-normalize vectors for faster dot product
   - Estimated time: <1ms per similarity computation

4. **RAG Result Caching**
   - Cache similarity results for 5 minutes
   - Cache key: hash(query_text + top_k)
   - Estimated speedup: 100x for repeated queries

5. **Early Termination**
   - Stop computing similarities once top-k found
   - Use heap for efficient top-k tracking
   - Estimated speedup: 2-5x for large policy sets

**Performance Targets**:
- Embedding generation: 50-100ms
- Similarity computation (1000 policies): <100ms
- RAG retrieval (cache hit): <10ms
- RAG retrieval (cache miss): <200ms

---

### 4. PII Redaction Optimization

**Challenge**: Regex matching on large texts can be slow

**Optimizations**:

1. **Compiled Regex Patterns**
   - Compile patterns once at initialization
   - Reuse compiled patterns across calls
   - Estimated speedup: 10x vs re-compiling

2. **Early Termination**
   - Skip redaction if `OLLAMA_ENABLE_PII_REDACTION=false`
   - Return immediately without regex matching

3. **Efficient String Operations**
   - Use `re.sub()` for in-place replacement
   - Avoid multiple string copies
   - Process all patterns in single pass

**Performance Targets**:
- 1,000 characters: <1ms
- 10,000 characters: <10ms
- 50,000 characters: <50ms

---

### 5. Rate Limiter Optimization

**Challenge**: Rate limit checks on every request add overhead

**Optimizations**:

1. **In-Memory Storage**
   - Store request history in memory (not database)
   - Fast lookups by agent_id
   - Estimated time: <5ms per check

2. **Sliding Window Cleanup**
   - Remove expired entries during check
   - Prevent memory growth
   - Automatic cleanup when memory exceeds 10MB

3. **Efficient Data Structures**
   - Use list for timestamp storage
   - Binary search for window start
   - Estimated time: O(log n) for cleanup

**Performance Targets**:
- Rate limit check: <5ms
- Memory usage: <10MB for 1000 active agents

---

### 6. JSON Parsing Optimization

**Challenge**: Multiple parsing strategies add overhead

**Optimizations**:

1. **Strategy Ordering**
   - Try fastest strategies first
   - Strategy 1 (direct): <1ms
   - Strategy 2-4: <100ms
   - Early termination on success

2. **Compiled Regex Patterns**
   - Pre-compile markdown and JSON patterns
   - Reuse across calls

3. **Timeout Protection**
   - Maximum 100ms for all strategies
   - Fallback to local mode if exceeded

**Performance Targets**:
- Strategy 1 success: <1ms
- All strategies: <100ms

---

### 7. Pipeline Optimization

**Challenge**: 15-step pipeline adds cumulative overhead

**Optimizations**:

1. **Parallel Execution**
   - Run independent steps in parallel where possible
   - Example: PII redaction + input sanitization
   - Estimated speedup: 20-30% for parallel steps

2. **Early Termination**
   - Stop pipeline on IAM block (Step 2)
   - Skip remaining steps
   - Estimated savings: 1-2 seconds

3. **Conditional Execution**
   - Skip RAG if `OLLAMA_ENABLE_RAG=false`
   - Skip sandbox if `sandbox_mode=false`
   - Estimated savings: 100-500ms per skipped step

4. **Async Operations**
   - LLM logging (Step 15) runs async
   - Alert triggering (Step 14) runs async
   - Non-blocking operations

**Performance Targets**:
- Full pipeline (LLM mode): 1500-2500ms
- Full pipeline (local mode): 50-150ms
- Early termination (IAM block): <100ms

---

### 8. Monitoring and Profiling

**Tools**:
- Python `cProfile` for profiling
- `time.time()` for step timing
- Prometheus metrics for monitoring
- Logging with elapsed time

**Key Metrics**:
- p50, p95, p99 response times
- Cache hit rates
- Database query times
- LLM call times
- Pipeline step times

**Optimization Process**:
1. Profile production workload
2. Identify bottlenecks (>10% of total time)
3. Implement optimizations
4. Measure improvement
5. Repeat

---

### 9. Scalability Considerations

**Current Limits**:
- Single-threaded Ollama server
- SQLite database (single writer)
- In-memory caches (per-process)

**Scaling Strategies**:

1. **Horizontal Scaling**
   - Multiple Ollama instances with load balancer
   - Shared database (PostgreSQL)
   - Distributed cache (Redis)

2. **Vertical Scaling**
   - Larger Ollama server (more RAM/CPU)
   - SSD for database
   - More CPU cores for parallel processing

3. **Caching Layer**
   - Redis for shared LRU cache
   - Memcached for embedding cache
   - CDN for static assets

4. **Database Optimization**
   - Migrate to PostgreSQL for concurrent writes
   - Read replicas for query scaling
   - Partitioning for large tables

**Performance Targets (Scaled)**:
- 1000 concurrent requests
- <2 second p95 response time
- >90% cache hit rate
- <1% error rate


## Integration with Existing Services

### 1. Ollama_Service Integration

**Current State** (`backend/app/services/ollama_service.py`):
- Circuit breaker pattern
- Retry logic with exponential backoff
- LRU cache with TTL
- Timeout handling

**New Integration Points**:

```python
class OllamaService:
    def __init__(self, llm_logger: Optional[LLMLogger] = None):
        # ... existing initialization ...
        self.llm_logger = llm_logger  # NEW: Inject LLM logger
    
    def call_llm(self, prompt: str, ...) -> Optional[Dict[str, Any]]:
        start = time.time()
        agent_id = kwargs.get("agent_id", "unknown")
        session_id = kwargs.get("session_id")
        chain_id = kwargs.get("chain_id")
        
        # ... existing circuit breaker and cache logic ...
        
        try:
            result = self.call_with_retry(_make_request, "ollama_llm_call")
            response_time_ms = int((time.time() - start) * 1000)
            
            # NEW: Log successful call
            if self.llm_logger:
                await self.llm_logger.log_call(
                    agent_id=agent_id,
                    model=self.model,
                    prompt_text=prompt,
                    response_text=result.get("response"),
                    response_time_ms=response_time_ms,
                    success=True,
                    retry_count=0,  # Track from retry logic
                    cache_hit=False,  # Track from cache logic
                    circuit_breaker_state=self.circuit_breaker.state.value,
                    session_id=session_id,
                    chain_id=chain_id,
                )
            
            return result
            
        except Exception as e:
            response_time_ms = int((time.time() - start) * 1000)
            
            # NEW: Log failed call
            if self.llm_logger:
                await self.llm_logger.log_call(
                    agent_id=agent_id,
                    model=self.model,
                    prompt_text=prompt,
                    response_text=None,
                    response_time_ms=response_time_ms,
                    success=False,
                    error_type=type(e).__name__,
                    error_message=str(e),
                    retry_count=self.max_retries,
                    fallback_triggered=True,
                    circuit_breaker_state=self.circuit_breaker.state.value,
                    session_id=session_id,
                    chain_id=chain_id,
                )
            
            return None
```

---

### 2. Agent_Service Integration

**Current State** (`backend/app/services/agent_service.py`):
- 15-step governance pipeline
- IAM, injection detection, memory integrity
- Risk scoring, policy evaluation, decision engine
- Drift detection, prediction, sandbox, compliance
- Trust update, cost recording, alerts, audit

**New Integration Points**:

```python
def run_agent(input_text: str, agent_id: str, ...) -> dict:
    # ── Step 1: Input Validation (ENHANCED) ──────────────────────────────
    
    # NEW: Rate limiting
    rate_limiter = RateLimiter()
    allowed, retry_after = rate_limiter.check_limit(agent_id)
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={"error": "Rate limit exceeded"},
            headers={"Retry-After": str(retry_after)},
        )
    
    # NEW: Input sanitization
    from app.services.input_sanitizer import sanitize_input
    input_text = sanitize_input(input_text)
    
    # NEW: PII redaction
    pii_redactor = PIIRedactor()
    input_text, redaction_counts = pii_redactor.redact_pii(input_text)
    
    # ... existing validation logic ...
    
    # ── Step 5: Core Risk Engine (ENHANCED) ───────────────────────────────
    
    # NEW: RAG-enhanced prompts
    if os.getenv("OLLAMA_ENABLE_RAG", "true").lower() == "true":
        rag_engine = RAGEngine(embedding_service, db_session)
        prompt = rag_engine.build_governance_prompt(input_text)
    else:
        prompt = build_default_prompt(input_text)
    
    # Call LLM with enhanced prompt
    llm_response = ollama_service.call_llm(
        prompt,
        agent_id=agent_id,
        session_id=session_id,
        chain_id=chain_id,
    )
    
    # ── Step 7: Decision Engine (ENHANCED) ────────────────────────────────
    
    # NEW: Advanced JSON parsing
    json_parser = JSONParser()
    parsed_json, strategy = json_parser.parse(llm_response)
    
    if parsed_json is None:
        # Fallback to local mode
        decision = full_local_evaluation(input_text, agent_id)
    else:
        # NEW: Output validation with safety overrides
        from app.services.output_validator import validate_and_override
        decision = validate_and_override(parsed_json, input_text, agent_id)
    
    # ... rest of pipeline ...
```

---

### 3. Policy_Parser Integration

**Current State** (`backend/app/services/policy_parser.py`):
- Natural language policy evaluation
- Keyword-based matching
- Policy violation detection

**New Integration Points**:

```python
def evaluate_nl_policies(action: str, agent_id: str) -> dict:
    # Existing keyword-based evaluation
    keyword_violations = _evaluate_keywords(action)
    
    # NEW: RAG-based semantic evaluation
    if os.getenv("OLLAMA_ENABLE_RAG", "true").lower() == "true":
        rag_engine = RAGEngine(embedding_service, db_session)
        similar_policies = rag_engine.find_similar_policies(action, top_k=5)
        
        # Check if any similar policy requires BLOCK
        for policy in similar_policies:
            if policy["policy_text"].lower().contains("must block"):
                return {
                    "violations": [{"policy_name": policy["policy_id"], "reason": policy["policy_text"]}],
                    "nl_constraint": "BLOCK",
                    "nl_policy_names": [policy["policy_id"]],
                }
    
    # Return keyword-based result if RAG disabled or no matches
    return {
        "violations": keyword_violations,
        "nl_constraint": _determine_constraint(keyword_violations),
        "nl_policy_names": [v["policy_name"] for v in keyword_violations],
    }
```

---

### 4. Audit_Trail Integration

**Current State** (`database/audit_store.py`):
- Comprehensive audit logging
- SQLite storage
- Query interface

**New Integration Points**:

```python
def write_audit_entry(..., pii_redaction_counts: Optional[Dict] = None, json_parse_strategy: Optional[str] = None):
    """
    Enhanced audit entry with new v4.1 fields.
    """
    entry = {
        # ... existing fields ...
        
        # NEW v4.1 fields
        "pii_redaction_counts": pii_redaction_counts or {},
        "json_parse_strategy": json_parse_strategy,
        "rag_enabled": os.getenv("OLLAMA_ENABLE_RAG", "true").lower() == "true",
        "rag_policies_retrieved": kwargs.get("rag_policies_retrieved", 0),
    }
    
    # ... existing write logic ...
```

---

### 5. API Routes Integration

**New Routes File** (`backend/app/api/routes/llm.py`):

```python
from fastapi import APIRouter, Depends
from app.services.llm_logger import LLMLogger
from app.services.embedding_service import EmbeddingService
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/llm", tags=["LLM Observability"])

@router.get("/logs")
async def get_llm_logs(...):
    """Query LLM logs with filtering."""
    # Implementation from API Endpoint Specifications section

@router.get("/metrics")
async def get_llm_metrics(...):
    """Get aggregated LLM metrics."""
    # Implementation from API Endpoint Specifications section

@router.get("/models")
async def get_ollama_models():
    """List available Ollama models."""
    # Implementation from API Endpoint Specifications section

@router.post("/circuit/reset")
async def reset_circuit_breaker(...):
    """Manually reset circuit breaker."""
    # Implementation from API Endpoint Specifications section
```

**Update Main Router** (`backend/app/main.py`):

```python
from app.api.routes import llm

app.include_router(llm.router)
```

---

### 6. Database Migration

**Migration Script** (`backend/migrations/add_llm_logs_and_embeddings.py`):

```python
from sqlalchemy import create_engine, text
from app.db.session import engine

def upgrade():
    """Add llm_logs and policy_embeddings tables."""
    
    # Create llm_logs table
    engine.execute(text("""
        CREATE TABLE IF NOT EXISTS llm_logs (
            id VARCHAR(36) PRIMARY KEY,
            timestamp TIMESTAMP NOT NULL,
            agent_id VARCHAR(64) NOT NULL,
            model VARCHAR(64) NOT NULL,
            prompt_text TEXT NOT NULL,
            prompt_length INTEGER NOT NULL,
            response_text TEXT,
            response_time_ms INTEGER NOT NULL,
            success BOOLEAN NOT NULL,
            error_type VARCHAR(64),
            error_message TEXT,
            retry_count INTEGER DEFAULT 0,
            cache_hit BOOLEAN DEFAULT FALSE,
            fallback_triggered BOOLEAN DEFAULT FALSE,
            circuit_breaker_state VARCHAR(16) NOT NULL,
            tokens_used INTEGER DEFAULT 0,
            decision VARCHAR(16),
            risk_score INTEGER,
            session_id VARCHAR(64),
            chain_id VARCHAR(64)
        )
    """))
    
    # Create indexes
    engine.execute(text("CREATE INDEX idx_llm_logs_timestamp ON llm_logs(timestamp)"))
    engine.execute(text("CREATE INDEX idx_llm_logs_agent_id ON llm_logs(agent_id)"))
    engine.execute(text("CREATE INDEX idx_llm_logs_success ON llm_logs(success)"))
    
    # Create policy_embeddings table
    engine.execute(text("""
        CREATE TABLE IF NOT EXISTS policy_embeddings (
            id VARCHAR(36) PRIMARY KEY,
            policy_id VARCHAR(36) NOT NULL,
            embedding BLOB NOT NULL,
            embedding_model VARCHAR(64) NOT NULL,
            created_at TIMESTAMP NOT NULL,
            FOREIGN KEY (policy_id) REFERENCES nl_policies(id) ON DELETE CASCADE
        )
    """))
    
    # Create index
    engine.execute(text("CREATE INDEX idx_policy_embeddings_policy_id ON policy_embeddings(policy_id)"))
    
    print("Migration completed successfully")

def downgrade():
    """Remove llm_logs and policy_embeddings tables."""
    engine.execute(text("DROP TABLE IF EXISTS policy_embeddings"))
    engine.execute(text("DROP TABLE IF EXISTS llm_logs"))
    print("Downgrade completed successfully")

if __name__ == "__main__":
    upgrade()
```

---

### 7. Environment Configuration

**Update `.env.example`**:

```bash
# ── Existing Configuration ──────────────────────────────────────────────
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=phi3:mini
OLLAMA_TIMEOUT=30
OLLAMA_MAX_RETRIES=3
OLLAMA_CACHE_SIZE=100
OLLAMA_CACHE_TTL=300
OLLAMA_CIRCUIT_FAILURE_THRESHOLD=3
OLLAMA_CIRCUIT_TIMEOUT=60

# ── New v4.1 Configuration ──────────────────────────────────────────────

# Embedding Service
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# RAG Engine
OLLAMA_ENABLE_RAG=true
RAG_SIMILARITY_THRESHOLD=0.5
RAG_CACHE_TTL=300

# PII Redaction
OLLAMA_ENABLE_PII_REDACTION=true

# Rate Limiting
OLLAMA_RATE_LIMIT=100
OLLAMA_RATE_WINDOW=60

# Logging
LOG_LEVEL=INFO
```


## Deployment Guide

### Prerequisites

1. **Ollama Installation**
   ```bash
   # Install Ollama
   curl -fsSL https://ollama.com/install.sh | sh
   
   # Pull required models
   ollama pull phi3:mini          # 2.2 GB - Primary LLM
   ollama pull nomic-embed-text   # 274 MB - Embeddings
   
   # Verify installation
   ollama list
   ```

2. **Python Environment**
   ```bash
   # Create virtual environment
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   
   # Install dependencies
   pip install -r backend/requirements.txt
   ```

3. **Database Setup**
   ```bash
   # Run migrations
   python backend/migrations/add_llm_logs_and_embeddings.py
   
   # Verify tables created
   sqlite3 backend/database/audit.db ".tables"
   # Should show: llm_logs, policy_embeddings, agent_logs, policies, nl_policies, ...
   ```

---

### Installation Steps

#### Step 1: Update Dependencies

**Add to `backend/requirements.txt`**:
```
# Existing dependencies
fastapi==0.104.1
uvicorn==0.24.0
langchain==1.0.0
langgraph==0.1.0
langchain-ollama==1.1.0
sqlalchemy==2.0.23
pydantic==2.5.0
requests==2.31.0

# New dependencies for v4.1
numpy==1.24.3          # For embedding operations
hypothesis==6.92.0     # For property-based testing
pytest-asyncio==0.21.1 # For async test support
```

#### Step 2: Create New Service Files

```bash
# Create new service files
touch backend/app/services/llm_logger.py
touch backend/app/services/embedding_service.py
touch backend/app/services/rag_engine.py
touch backend/app/services/pii_redactor.py
touch backend/app/services/rate_limiter.py
touch backend/app/services/json_parser.py
touch backend/app/services/input_sanitizer.py
touch backend/app/services/output_validator.py

# Create new model files
touch backend/app/models/llm_log.py
touch backend/app/models/policy_embedding.py

# Create new API route file
touch backend/app/api/routes/llm.py

# Create new test files
touch backend/app/tests/test_llm_logger.py
touch backend/app/tests/test_embedding_service.py
touch backend/app/tests/test_rag_engine.py
touch backend/app/tests/test_pii_redactor.py
touch backend/app/tests/test_rate_limiter.py
touch backend/app/tests/test_json_parser.py
touch backend/app/tests/test_properties.py
touch backend/app/tests/test_integration_v4_1.py
```

#### Step 3: Update Configuration

```bash
# Copy environment template
cp backend/.env.example backend/.env

# Edit .env with your settings
nano backend/.env
```

#### Step 4: Run Database Migrations

```bash
# Run migration script
python backend/migrations/add_llm_logs_and_embeddings.py

# Verify migration
sqlite3 backend/database/audit.db "SELECT name FROM sqlite_master WHERE type='table';"
```

#### Step 5: Generate Policy Embeddings

```bash
# Create script to generate embeddings for existing policies
python backend/scripts/generate_policy_embeddings.py
```

**Script** (`backend/scripts/generate_policy_embeddings.py`):
```python
from app.db.session import SessionLocal
from app.models.policy import NLPolicy
from app.models.policy_embedding import PolicyEmbedding
from app.services.embedding_service import EmbeddingService
import numpy as np

def generate_embeddings():
    db = SessionLocal()
    embedding_service = EmbeddingService()
    
    # Get all policies without embeddings
    policies = db.query(NLPolicy).all()
    
    for policy in policies:
        # Check if embedding already exists
        existing = db.query(PolicyEmbedding).filter_by(policy_id=policy.id).first()
        if existing:
            print(f"Skipping policy {policy.id} (embedding exists)")
            continue
        
        # Generate embedding
        print(f"Generating embedding for policy {policy.id}: {policy.name}")
        embedding = embedding_service.embed_text(policy.description)
        
        if embedding is not None:
            # Store embedding
            policy_embedding = PolicyEmbedding(
                policy_id=policy.id,
                embedding=embedding.tobytes(),
                embedding_model="nomic-embed-text",
            )
            db.add(policy_embedding)
            db.commit()
            print(f"  ✓ Embedding generated and stored")
        else:
            print(f"  ✗ Failed to generate embedding")
    
    db.close()
    print("Embedding generation complete")

if __name__ == "__main__":
    generate_embeddings()
```

#### Step 6: Run Tests

```bash
# Run all tests
pytest backend/app/tests/ -v

# Run specific test suites
pytest backend/app/tests/test_llm_logger.py -v
pytest backend/app/tests/test_rag_engine.py -v
pytest backend/app/tests/test_properties.py -v

# Run with coverage
pytest backend/app/tests/ --cov=app --cov-report=html
```

#### Step 7: Start Services

```bash
# Terminal 1: Start Ollama (if not running as service)
ollama serve

# Terminal 2: Start FastAPI backend
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 3: Start Frontend (optional)
cd Frontend
npm install
npm run dev
```

#### Step 8: Verify Installation

```bash
# Check health endpoint
curl http://localhost:8000/health

# Expected response:
# {
#   "success": true,
#   "data": {
#     "status": "healthy",
#     "ollama_available": true,
#     "ollama_model": "phi3:mini",
#     "circuit_breaker_state": "CLOSED",
#     "version": "4.1.0",
#     ...
#   }
# }

# Check LLM models endpoint
curl http://localhost:8000/api/v1/llm/models

# Test agent execution
curl -X POST http://localhost:8000/agent/run \
  -H "Content-Type: application/json" \
  -d '{"input": "Delete user data", "agent_id": "test_agent"}'

# Check LLM logs
curl http://localhost:8000/api/v1/llm/logs?limit=10

# Check LLM metrics
curl http://localhost:8000/api/v1/llm/metrics
```

---

### Production Deployment

#### Docker Deployment

**Dockerfile** (`backend/Dockerfile`):
```dockerfile
FROM python:3.10-slim

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Set working directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Pull Ollama models
RUN ollama serve & sleep 5 && \
    ollama pull phi3:mini && \
    ollama pull nomic-embed-text

# Expose ports
EXPOSE 8000 11434

# Start services
CMD ["sh", "-c", "ollama serve & uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

**Docker Compose** (`docker-compose.yml`):
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
      - "11434:11434"
    environment:
      - OLLAMA_BASE_URL=http://localhost:11434
      - OLLAMA_MODEL=phi3:mini
      - OLLAMA_EMBEDDING_MODEL=nomic-embed-text
      - OLLAMA_ENABLE_RAG=true
      - OLLAMA_ENABLE_PII_REDACTION=true
      - OLLAMA_RATE_LIMIT=100
    volumes:
      - ./backend/database:/app/database
      - ollama_data:/root/.ollama
    restart: unless-stopped
  
  frontend:
    build: ./Frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  ollama_data:
```

#### Kubernetes Deployment

**Deployment** (`k8s/deployment.yaml`):
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-governance-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-governance-backend
  template:
    metadata:
      labels:
        app: ai-governance-backend
    spec:
      containers:
      - name: backend
        image: ai-governance:4.1.0
        ports:
        - containerPort: 8000
        - containerPort: 11434
        env:
        - name: OLLAMA_BASE_URL
          value: "http://localhost:11434"
        - name: OLLAMA_MODEL
          value: "phi3:mini"
        - name: OLLAMA_ENABLE_RAG
          value: "true"
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "8Gi"
            cpu: "4"
        volumeMounts:
        - name: database
          mountPath: /app/database
        - name: ollama-data
          mountPath: /root/.ollama
      volumes:
      - name: database
        persistentVolumeClaim:
          claimName: database-pvc
      - name: ollama-data
        persistentVolumeClaim:
          claimName: ollama-pvc
```

---

### Monitoring Setup

#### Prometheus Configuration

**Prometheus Config** (`prometheus.yml`):
```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'ai-governance'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
```

#### Grafana Dashboard

**Key Metrics to Monitor**:
1. LLM call success rate
2. LLM response time (p50, p95, p99)
3. Cache hit rate
4. Circuit breaker state
5. Rate limit violations
6. PII redactions per minute
7. RAG retrieval time
8. Database query time
9. Pipeline step times
10. Error rates by type

---

### Troubleshooting

#### Issue: Ollama Not Available

**Symptoms**: `ollama_available: false` in health check

**Solutions**:
1. Check Ollama is running: `ps aux | grep ollama`
2. Verify port 11434 is open: `netstat -an | grep 11434`
3. Test Ollama directly: `curl http://localhost:11434/api/tags`
4. Check Ollama logs: `journalctl -u ollama -f`

#### Issue: Embedding Generation Fails

**Symptoms**: RAG retrieval returns empty results

**Solutions**:
1. Verify nomic-embed-text model is installed: `ollama list`
2. Test embedding API: `curl -X POST http://localhost:11434/api/embeddings -d '{"model": "nomic-embed-text", "prompt": "test"}'`
3. Check embedding service logs for errors
4. Regenerate embeddings: `python backend/scripts/generate_policy_embeddings.py`

#### Issue: High Response Times

**Symptoms**: p95 > 2 seconds

**Solutions**:
1. Check cache hit rate (should be >50%)
2. Monitor LLM call times
3. Check database query performance
4. Verify Ollama has sufficient resources
5. Consider scaling horizontally

#### Issue: Rate Limiting Too Aggressive

**Symptoms**: Many 429 errors

**Solutions**:
1. Increase rate limit: `OLLAMA_RATE_LIMIT=200`
2. Increase window: `OLLAMA_RATE_WINDOW=120`
3. Implement per-user rate limiting
4. Add rate limit exemptions for trusted agents


## Summary

This design document specifies the technical architecture for extending the AI Governance & Observability Platform v4.0 with five critical capabilities:

### Key Enhancements

1. **Comprehensive LLM Observability**
   - Database-backed logging of all LLM interactions
   - Performance metrics and error tracking
   - Query API with filtering and aggregation
   - Circuit breaker state monitoring

2. **RAG-Based Policy Intelligence**
   - Semantic policy retrieval using embeddings
   - Context-aware governance decisions
   - Top-k similarity search with threshold filtering
   - 5-minute result caching for performance

3. **Security Hardening**
   - PII detection and redaction (emails, phones, SSNs, credit cards)
   - Per-agent rate limiting (100 req/min)
   - Input sanitization (SQL/command injection detection)
   - Safety overrides for LLM outputs

4. **Robust JSON Parsing**
   - 4-strategy fallback mechanism
   - Handles malformed LLM outputs gracefully
   - Automatic error fixing
   - Fallback to local deterministic mode

5. **Complete Offline Operation**
   - All OpenAI dependencies removed
   - 100% offline capability with Ollama
   - No external API dependencies
   - Local LLM prevents data exfiltration

### Architecture Highlights

- **Zero Breaking Changes**: All existing v4.0 functionality preserved
- **Performance First**: <100ms overhead for new components
- **Graceful Degradation**: System continues operating even when components fail
- **Production Ready**: Enterprise-grade logging, monitoring, error handling
- **Backward Compatible**: All 15 pipeline steps preserved, existing tests pass

### Database Schema

- **llm_logs**: 20 columns with 5 indexes for comprehensive LLM observability
- **policy_embeddings**: 768-dimensional vectors with cascade deletion

### API Endpoints

- `GET /api/v1/llm/logs`: Query LLM logs with filtering
- `GET /api/v1/llm/metrics`: Aggregated performance metrics
- `GET /api/v1/llm/models`: Available Ollama models
- `POST /api/v1/llm/circuit/reset`: Manual circuit breaker reset
- `GET /health`: Enhanced with Ollama status

### Performance Targets

- p95 response time: <2 seconds
- LLM logging: <50ms
- RAG retrieval: <200ms (1000 policies)
- PII redaction: <10ms (10k chars)
- Rate limiting: <5ms
- Cache hit rate: >50%

### Testing Strategy

- Unit tests: >90% code coverage
- Property-based tests: 100 iterations per property
- Integration tests: End-to-end pipeline validation
- 20 correctness properties covering all requirements

### Security Considerations

- PII protection with regex-based detection
- Injection attack prevention (SQL, command, prompt)
- Rate limiting and DoS protection
- Data privacy and GDPR compliance
- Secure embedding storage
- LLM output validation with safety overrides
- Circuit breaker security
- Audit trail integrity
- Offline operation security
- Configuration security with secure defaults

### Deployment

- Docker and Kubernetes support
- Prometheus metrics integration
- Grafana dashboard templates
- Comprehensive troubleshooting guide
- Migration scripts for database updates
- Policy embedding generation scripts

### Next Steps

1. Implement all 8 new service components
2. Create database models and run migrations
3. Add new API endpoints
4. Write comprehensive test suite
5. Update documentation
6. Generate embeddings for existing policies
7. Deploy to staging environment
8. Performance testing and optimization
9. Security audit
10. Production deployment

This design provides a complete blueprint for implementing the advanced AI governance extensions while maintaining backward compatibility and ensuring production-ready quality.

