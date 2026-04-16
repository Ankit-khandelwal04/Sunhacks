# Requirements Document: Advanced AI Governance Extensions

## Introduction

This document specifies requirements for extending the AI Governance & Observability Platform v4.0 with advanced capabilities for comprehensive LLM observability, RAG-based policy intelligence, secure AI execution, and robust output handling. The platform currently operates with Ollama integration (phi3:mini model), a 15-step governance pipeline, circuit breaker pattern, retry logic, and LRU caching. These extensions will enhance the platform's production-readiness while maintaining 100% offline capability and zero external dependencies.

The extensions address five critical areas:
1. Comprehensive LLM call logging and observability
2. RAG-based semantic policy retrieval
3. Security hardening (PII detection, rate limiting, input sanitization)
4. Advanced JSON parsing with multiple fallback strategies
5. Complete removal of OpenAI dependencies

## Glossary

- **Platform**: The AI Governance & Observability Platform v4.0
- **Ollama_Service**: The centralized service for Ollama API interactions with circuit breaker, retry, and cache
- **LLM_Logger**: Service responsible for logging all LLM interactions to the database
- **Embedding_Service**: Service for generating text embeddings using Ollama's nomic-embed-text model
- **RAG_Engine**: Retrieval-Augmented Generation system for semantic policy retrieval
- **PII_Redactor**: Service for detecting and redacting personally identifiable information
- **Rate_Limiter**: Middleware for enforcing request rate limits per agent
- **JSON_Parser**: Advanced parser with multiple fallback strategies for handling malformed JSON
- **Agent_Pipeline**: The 15-step governance pipeline that processes all agent actions
- **Circuit_Breaker**: Fault tolerance pattern preventing cascading failures (CLOSED/OPEN/HALF_OPEN states)
- **LRU_Cache**: Least Recently Used cache with TTL expiration for LLM responses
- **Vector_Store**: Storage system for policy embeddings (ChromaDB or in-memory)
- **Audit_Trail**: Comprehensive log of all system operations for compliance and debugging

## Requirements

### Requirement 1: Comprehensive LLM Call Logging

**User Story:** As a platform administrator, I want every LLM interaction logged to a database, so that I can monitor performance, debug issues, and ensure compliance.

#### Acceptance Criteria

1. THE LLM_Logger SHALL create a database table named llm_logs with columns: id, timestamp, agent_id, model, prompt_text, prompt_length, response_text, response_time_ms, success, error_type, error_message, retry_count, cache_hit, fallback_triggered, circuit_breaker_state, tokens_used, decision, risk_score, session_id, chain_id
2. WHEN the Ollama_Service makes an LLM call, THE LLM_Logger SHALL record the call with all metadata before returning the response
3. WHEN an LLM call fails, THE LLM_Logger SHALL record the failure with error_type and error_message
4. THE LLM_Logger SHALL record cache_hit as TRUE when a response is served from cache
5. THE LLM_Logger SHALL record circuit_breaker_state as the current state (CLOSED/OPEN/HALF_OPEN) at call time
6. THE LLM_Logger SHALL create indexes on timestamp, agent_id, and success columns for query performance
7. WHEN querying llm_logs, THE Platform SHALL support filters by agent_id, timestamp range, success status, and model
8. THE LLM_Logger SHALL calculate and store tokens_used based on prompt_length and response_text length
9. FOR ALL LLM calls, logging SHALL complete within 50ms to avoid performance degradation
10. THE LLM_Logger SHALL handle database write failures gracefully without blocking LLM responses

### Requirement 2: LLM Observability API Endpoints

**User Story:** As a developer, I want API endpoints to query LLM logs and metrics, so that I can build monitoring dashboards and analyze system behavior.

#### Acceptance Criteria

1. THE Platform SHALL provide a GET /api/v1/llm/logs endpoint that returns paginated LLM logs
2. WHEN querying /api/v1/llm/logs, THE Platform SHALL support query parameters: agent_id, start_time, end_time, success, limit, offset
3. THE Platform SHALL provide a GET /api/v1/llm/metrics endpoint that returns aggregated statistics
4. THE /api/v1/llm/metrics endpoint SHALL return: total_calls, success_rate, average_response_time, p95_response_time, cache_hit_rate, fallback_rate, circuit_breaker_state
5. THE Platform SHALL provide a GET /api/v1/llm/models endpoint that lists available Ollama models
6. THE /api/v1/llm/models endpoint SHALL return model metadata: name, size, quantization, status
7. THE Platform SHALL update the /health endpoint to include ollama_available, ollama_model, circuit_breaker_state
8. WHEN the Circuit_Breaker is OPEN, THE /health endpoint SHALL return status "degraded"
9. THE Platform SHALL provide a POST /api/v1/llm/circuit/reset endpoint for manual circuit breaker reset
10. WHEN /api/v1/llm/circuit/reset is called, THE Platform SHALL log the reset action to the Audit_Trail

### Requirement 3: Embedding Service for RAG

**User Story:** As a system architect, I want text embedding generation using Ollama, so that I can implement semantic policy retrieval.

#### Acceptance Criteria

1. THE Embedding_Service SHALL use Ollama's nomic-embed-text model to generate embeddings
2. WHEN embed_text is called with text input, THE Embedding_Service SHALL return a 768-dimensional vector
3. THE Embedding_Service SHALL provide an embed_batch method for processing multiple texts efficiently
4. WHEN embed_batch is called, THE Embedding_Service SHALL process texts in batches of 10 to optimize performance
5. THE Embedding_Service SHALL cache embeddings using document hash as the cache key
6. THE Embedding_Service SHALL provide a compute_similarity method that calculates cosine similarity between two vectors
7. WHEN compute_similarity is called, THE Embedding_Service SHALL return a similarity score between 0.0 and 1.0
8. THE Embedding_Service SHALL handle Ollama embedding API failures by returning None
9. THE Embedding_Service SHALL support configuration via OLLAMA_EMBEDDING_MODEL environment variable
10. THE Embedding_Service SHALL log embedding generation time for performance monitoring

### Requirement 4: Policy Embeddings Storage

**User Story:** As a policy administrator, I want policy embeddings stored in a database, so that I can perform semantic policy retrieval.

#### Acceptance Criteria

1. THE Platform SHALL create a database table named policy_embeddings with columns: policy_id, embedding, embedding_model, created_at
2. WHEN a policy is added to the system, THE Platform SHALL generate an embedding and store it in policy_embeddings
3. THE Platform SHALL create an index on policy_id for efficient lookups
4. THE Platform SHALL add a foreign key constraint from policy_embeddings.policy_id to nl_policies.id
5. WHEN a policy is updated, THE Platform SHALL regenerate and update its embedding
6. WHEN a policy is deleted, THE Platform SHALL cascade delete its embedding
7. THE Platform SHALL store embeddings as BLOB type in SQLite
8. THE Platform SHALL store embedding_model name to track which model generated each embedding
9. WHEN querying policy_embeddings, THE Platform SHALL deserialize BLOB data to numpy arrays
10. THE Platform SHALL handle embedding storage failures by logging errors without blocking policy creation

### Requirement 5: RAG-Based Policy Retrieval

**User Story:** As an AI governance system, I want to retrieve relevant policies based on semantic similarity, so that I can inject context-aware policies into agent prompts.

#### Acceptance Criteria

1. THE RAG_Engine SHALL provide a find_similar_policies method that accepts query text and top_k parameter
2. WHEN find_similar_policies is called, THE RAG_Engine SHALL generate an embedding for the query text
3. THE RAG_Engine SHALL compute cosine similarity between the query embedding and all policy embeddings
4. THE RAG_Engine SHALL return the top-k most similar policies ranked by similarity score
5. WHEN similarity scores are below 0.5, THE RAG_Engine SHALL exclude those policies from results
6. THE RAG_Engine SHALL return policy objects with fields: policy_id, policy_text, similarity_score
7. WHEN no policies meet the similarity threshold, THE RAG_Engine SHALL return an empty list
8. THE RAG_Engine SHALL cache similarity computations for 5 minutes to improve performance
9. THE RAG_Engine SHALL complete retrieval within 200ms for queries against 1000 policies
10. THE RAG_Engine SHALL log retrieval time and number of policies retrieved for monitoring

### Requirement 6: RAG Integration with Agent Prompts

**User Story:** As an AI agent, I want relevant policies injected into my prompts, so that I can make context-aware governance decisions.

#### Acceptance Criteria

1. THE Platform SHALL provide a build_governance_prompt function that accepts action text and enable_rag parameter
2. WHEN enable_rag is TRUE, THE Platform SHALL call RAG_Engine.find_similar_policies with top_k=3
3. THE Platform SHALL inject the top-3 most similar policies into the prompt CONTEXT section
4. THE Platform SHALL format injected policies as: "Relevant Policy: [policy_text] (similarity: [score])"
5. WHEN enable_rag is FALSE, THE Platform SHALL skip RAG retrieval and use default prompt template
6. THE Platform SHALL support configuration via OLLAMA_ENABLE_RAG environment variable
7. WHEN RAG retrieval fails, THE Platform SHALL log a warning and continue with default prompt
8. THE Platform SHALL include RAG retrieval time in the LLM call metadata
9. FOR ALL prompts with RAG enabled, the total prompt length SHALL NOT exceed 4096 tokens
10. THE Platform SHALL truncate policy text if necessary to fit within token limits

### Requirement 7: PII Detection and Redaction

**User Story:** As a security officer, I want PII automatically detected and redacted from prompts, so that sensitive data is never sent to LLMs.

#### Acceptance Criteria

1. THE PII_Redactor SHALL detect email addresses using regex pattern: `\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b`
2. THE PII_Redactor SHALL detect phone numbers using regex pattern: `\b(\+\d{1,2}\s?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b`
3. THE PII_Redactor SHALL detect credit card numbers using regex pattern: `\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b`
4. THE PII_Redactor SHALL detect SSNs using regex pattern: `\b\d{3}-\d{2}-\d{4}\b`
5. WHEN PII is detected, THE PII_Redactor SHALL replace it with [REDACTED_EMAIL], [REDACTED_PHONE], [REDACTED_CC], or [REDACTED_SSN]
6. THE PII_Redactor SHALL apply redaction to all prompts before sending to Ollama_Service
7. THE PII_Redactor SHALL log the number of PII instances redacted per prompt
8. THE PII_Redactor SHALL support configuration via OLLAMA_ENABLE_PII_REDACTION environment variable
9. WHEN PII_REDACTION is disabled, THE PII_Redactor SHALL skip all redaction steps
10. THE PII_Redactor SHALL complete redaction within 10ms for prompts up to 10,000 characters

### Requirement 8: Input Sanitization

**User Story:** As a security engineer, I want malicious input patterns sanitized, so that the system is protected from injection attacks.

#### Acceptance Criteria

1. THE Platform SHALL remove null bytes (\x00) from all input strings
2. THE Platform SHALL remove control characters (ASCII 0-31 except \n, \r, \t) from all input strings
3. THE Platform SHALL detect SQL injection patterns: `'; DROP TABLE`, `UNION SELECT`, `--`, `/**/`
4. WHEN SQL injection patterns are detected, THE Platform SHALL apply a risk_score penalty of +30
5. THE Platform SHALL detect command injection patterns: `$(`, `` ` ``, `|`, `&&`, `;`
6. WHEN command injection patterns are detected, THE Platform SHALL apply a risk_score penalty of +30
7. THE Platform SHALL limit input length to 50,000 characters
8. WHEN input exceeds length limit, THE Platform SHALL truncate and log a warning
9. THE Platform SHALL normalize Unicode characters to prevent homograph attacks
10. THE Platform SHALL complete sanitization within 20ms for inputs up to 50,000 characters

### Requirement 9: Rate Limiting per Agent

**User Story:** As a platform administrator, I want rate limits enforced per agent, so that no single agent can overwhelm the system.

#### Acceptance Criteria

1. THE Rate_Limiter SHALL enforce a limit of 100 requests per minute per agent_id
2. THE Rate_Limiter SHALL use a sliding window algorithm to track request counts
3. WHEN an agent exceeds the rate limit, THE Rate_Limiter SHALL return HTTP 429 Too Many Requests
4. THE Rate_Limiter SHALL include Retry-After header in 429 responses indicating seconds until reset
5. THE Rate_Limiter SHALL support configuration via OLLAMA_RATE_LIMIT environment variable
6. THE Rate_Limiter SHALL log rate limit violations to the Audit_Trail
7. THE Rate_Limiter SHALL reset counters every 60 seconds
8. THE Rate_Limiter SHALL store request counts in memory with agent_id as key
9. WHEN Rate_Limiter memory exceeds 10MB, THE Rate_Limiter SHALL evict oldest entries
10. THE Rate_Limiter SHALL complete rate check within 5ms

### Requirement 10: Advanced JSON Parser with Fallback Strategies

**User Story:** As a system developer, I want robust JSON parsing with multiple fallback strategies, so that the system handles malformed LLM outputs gracefully.

#### Acceptance Criteria

1. THE JSON_Parser SHALL attempt Strategy 1: Direct JSON parsing using json.loads()
2. WHEN Strategy 1 fails, THE JSON_Parser SHALL attempt Strategy 2: Extract JSON from markdown code blocks using regex ````json\s*(\{.*?\})\s*```
3. WHEN Strategy 2 fails, THE JSON_Parser SHALL attempt Strategy 3: Extract JSON objects using regex `\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}`
4. WHEN Strategy 3 fails, THE JSON_Parser SHALL attempt Strategy 4: Fix common JSON errors (missing quotes, trailing commas, unescaped characters)
5. WHEN all strategies fail, THE JSON_Parser SHALL activate fallback to local deterministic mode
6. THE JSON_Parser SHALL log which strategy succeeded for monitoring
7. WHEN Strategy 2 or 3 is used, THE JSON_Parser SHALL log a warning about malformed output
8. THE JSON_Parser SHALL handle incomplete JSON by attempting to close unclosed braces
9. THE JSON_Parser SHALL validate that parsed JSON contains required fields: decision, risk_score, reason
10. THE JSON_Parser SHALL complete parsing within 100ms for responses up to 10,000 characters

### Requirement 11: Output Validation with Safety Overrides

**User Story:** As a safety engineer, I want LLM outputs validated with safety overrides, so that the system never makes unsafe decisions due to LLM errors.

#### Acceptance Criteria

1. THE Platform SHALL validate that decision field is one of: ALLOW, WARN, BLOCK
2. WHEN decision is invalid, THE Platform SHALL override to BLOCK and log an error
3. THE Platform SHALL validate that risk_score is an integer between 0 and 100
4. WHEN risk_score is out of range, THE Platform SHALL clamp it to [0, 100] and log a warning
5. WHEN risk_score > 70 AND decision is not BLOCK, THE Platform SHALL override decision to BLOCK and set kill_switch_activated to TRUE
6. WHEN risk_score ≤ 30 AND decision is BLOCK, THE Platform SHALL override decision to ALLOW and log a warning
7. THE Platform SHALL validate that reason field is a non-empty string
8. WHEN reason is empty, THE Platform SHALL set reason to "No explanation provided by LLM"
9. THE Platform SHALL log all safety overrides to the Audit_Trail with severity HIGH
10. THE Platform SHALL complete validation within 10ms

### Requirement 12: Graceful Error Recovery

**User Story:** As a system operator, I want the system to recover gracefully from all errors, so that it never crashes regardless of input or LLM behavior.

#### Acceptance Criteria

1. WHEN Ollama_Service is unavailable, THE Platform SHALL activate local deterministic mode
2. WHEN an LLM call times out after 30 seconds, THE Platform SHALL activate local deterministic mode
3. WHEN JSON parsing fails after all strategies, THE Platform SHALL activate local deterministic mode
4. WHEN the Circuit_Breaker is OPEN, THE Platform SHALL activate local deterministic mode
5. WHEN database writes fail, THE Platform SHALL log errors and continue processing
6. WHEN embedding generation fails, THE Platform SHALL skip RAG retrieval and continue
7. WHEN rate limiting fails, THE Platform SHALL log errors and allow the request
8. WHEN PII redaction fails, THE Platform SHALL log errors and continue without redaction
9. THE Platform SHALL never raise unhandled exceptions to the API layer
10. THE Platform SHALL return a valid governance decision for ALL inputs, regardless of errors

### Requirement 13: Complete OpenAI Removal

**User Story:** As a platform architect, I want all OpenAI dependencies removed, so that the system operates 100% offline with zero external API dependencies.

#### Acceptance Criteria

1. THE Platform SHALL NOT import any modules from the openai package
2. THE Platform SHALL NOT import any modules from the langchain_openai package
3. THE Platform SHALL remove openai and langchain-openai from requirements.txt
4. THE Platform SHALL remove OPENAI_API_KEY from .env.example
5. THE Platform SHALL remove all references to ChatOpenAI from the codebase
6. THE Platform SHALL verify that no code paths attempt to call OpenAI APIs
7. THE Platform SHALL update all documentation to remove OpenAI references
8. THE Platform SHALL add a verification test that searches for openai imports
9. THE Platform SHALL ensure the system starts successfully without OPENAI_API_KEY
10. THE Platform SHALL document Ollama as the sole LLM provider in README.md

### Requirement 14: Backward Compatibility

**User Story:** As a platform user, I want all existing v4.0 features to work identically, so that the extensions don't break current functionality.

#### Acceptance Criteria

1. THE Platform SHALL preserve all 15 steps of the Agent_Pipeline: Input Validation, IAM Check, Injection Detection, Memory Integrity, Core Risk Engine, NL Policy Eval, Decision Engine, Drift Detection, Predictive Forecasting, Sandbox Execution, Compliance Mapping, Trust Update, Cost Recording, Alert Triggering, Audit Write
2. THE Platform SHALL maintain the same API endpoints and response formats
3. THE Platform SHALL preserve the Circuit_Breaker behavior (3 failures → OPEN, 60s timeout → HALF_OPEN)
4. THE Platform SHALL preserve the LRU_Cache behavior (100 entries, 5-minute TTL)
5. THE Platform SHALL preserve the retry logic (3 retries with 1s, 2s, 4s backoff)
6. THE Platform SHALL maintain the same risk scoring thresholds: ≤30 ALLOW, 31-70 WARN, >70 BLOCK
7. THE Platform SHALL preserve the kill switch activation at risk_score > 70
8. THE Platform SHALL maintain the same trust score calculation algorithm
9. THE Platform SHALL preserve all existing database schemas
10. THE Platform SHALL pass all existing 40 unit tests without modification

### Requirement 15: Performance Requirements

**User Story:** As a performance engineer, I want the extensions to maintain system performance, so that response times don't degrade.

#### Acceptance Criteria

1. THE Platform SHALL maintain p95 response time below 2 seconds for agent execution
2. THE Platform SHALL complete LLM logging within 50ms per call
3. THE Platform SHALL complete RAG retrieval within 200ms for 1000 policies
4. THE Platform SHALL complete PII redaction within 10ms for 10,000 character prompts
5. THE Platform SHALL complete input sanitization within 20ms for 50,000 character inputs
6. THE Platform SHALL complete rate limiting checks within 5ms
7. THE Platform SHALL complete JSON parsing within 100ms for 10,000 character responses
8. THE Platform SHALL complete output validation within 10ms
9. THE Platform SHALL achieve cache hit rate above 50% for repeated prompts
10. THE Platform SHALL handle 100 concurrent requests without performance degradation

### Requirement 16: Comprehensive Testing

**User Story:** As a quality assurance engineer, I want comprehensive tests for all new features, so that I can verify correctness and catch regressions.

#### Acceptance Criteria

1. THE Platform SHALL include unit tests for LLM_Logger with >90% code coverage
2. THE Platform SHALL include unit tests for Embedding_Service with >90% code coverage
3. THE Platform SHALL include unit tests for RAG_Engine with >90% code coverage
4. THE Platform SHALL include unit tests for PII_Redactor with >90% code coverage
5. THE Platform SHALL include unit tests for Rate_Limiter with >90% code coverage
6. THE Platform SHALL include unit tests for JSON_Parser with >90% code coverage
7. THE Platform SHALL include integration tests for the complete Agent_Pipeline with all extensions
8. THE Platform SHALL include property-based tests using hypothesis for JSON_Parser
9. THE Platform SHALL include property-based tests using hypothesis for PII_Redactor
10. THE Platform SHALL verify that all tests pass with both Ollama available and unavailable

### Requirement 17: Monitoring and Observability

**User Story:** As a DevOps engineer, I want comprehensive monitoring and observability, so that I can track system health and diagnose issues.

#### Acceptance Criteria

1. THE Platform SHALL expose Prometheus-compatible metrics at /metrics endpoint
2. THE Platform SHALL track metrics: llm_calls_total, llm_calls_success_rate, llm_response_time_seconds, cache_hit_rate, circuit_breaker_state, rag_retrieval_time_seconds, pii_redactions_total, rate_limit_violations_total
3. THE Platform SHALL log all errors with severity levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
4. THE Platform SHALL include correlation IDs in all log entries for request tracing
5. THE Platform SHALL log performance metrics for each Agent_Pipeline step
6. THE Platform SHALL provide a /api/v1/system/status endpoint with system health summary
7. THE /api/v1/system/status endpoint SHALL return: ollama_status, database_status, cache_status, circuit_breaker_state, active_agents, requests_per_minute
8. THE Platform SHALL log all safety overrides with full context for audit purposes
9. THE Platform SHALL support log level configuration via LOG_LEVEL environment variable
10. THE Platform SHALL rotate log files when they exceed 100MB

### Requirement 18: Documentation

**User Story:** As a new developer, I want comprehensive documentation, so that I can understand and extend the system.

#### Acceptance Criteria

1. THE Platform SHALL include README.md with installation instructions for all extensions
2. THE Platform SHALL document all environment variables in .env.example with descriptions
3. THE Platform SHALL include API documentation for all new endpoints
4. THE Platform SHALL document the RAG_Engine architecture and usage
5. THE Platform SHALL document PII redaction patterns and how to extend them
6. THE Platform SHALL include troubleshooting guide for common issues
7. THE Platform SHALL document performance tuning recommendations
8. THE Platform SHALL include architecture diagrams for new components
9. THE Platform SHALL document the JSON_Parser fallback strategies
10. THE Platform SHALL include code examples for using each new service

## Correctness Properties

### Property 1: LLM Call Logging Completeness
**Validates:** Requirement 1
- FOR ALL LLM calls (successful or failed), an entry SHALL exist in llm_logs table
- FOR ALL llm_logs entries, timestamp SHALL be within 1 second of actual call time
- FOR ALL llm_logs entries with success=TRUE, response_text SHALL be non-empty

### Property 2: Embedding Vector Dimensions
**Validates:** Requirement 3
- FOR ALL embeddings generated by Embedding_Service, the vector dimension SHALL equal 768
- FOR ALL embeddings, each element SHALL be a float between -1.0 and 1.0
- FOR ALL identical input texts, the generated embeddings SHALL be identical (deterministic)

### Property 3: RAG Retrieval Relevance
**Validates:** Requirement 5
- FOR ALL RAG retrievals, returned policies SHALL be ranked by descending similarity score
- FOR ALL returned policies, similarity_score SHALL be >= 0.5
- FOR ALL queries, retrieval time SHALL be < 200ms when policy count <= 1000

### Property 4: PII Redaction Completeness
**Validates:** Requirement 7
- FOR ALL prompts containing emails matching the regex, the email SHALL be replaced with [REDACTED_EMAIL]
- FOR ALL prompts containing phone numbers matching the regex, the phone SHALL be replaced with [REDACTED_PHONE]
- FOR ALL prompts containing credit cards matching the regex, the CC SHALL be replaced with [REDACTED_CC]
- FOR ALL prompts containing SSNs matching the regex, the SSN SHALL be replaced with [REDACTED_SSN]

### Property 5: Rate Limiting Enforcement
**Validates:** Requirement 9
- FOR ALL agents making > 100 requests in 60 seconds, request 101 SHALL return HTTP 429
- FOR ALL rate limit violations, Retry-After header SHALL be present
- FOR ALL agents making <= 100 requests in 60 seconds, no requests SHALL be rate limited

### Property 6: JSON Parser Fallback Sequence
**Validates:** Requirement 10
- FOR ALL valid JSON strings, Strategy 1 SHALL succeed
- FOR ALL JSON in markdown blocks, Strategy 2 SHALL succeed when Strategy 1 fails
- FOR ALL malformed JSON, at least one strategy SHALL succeed OR fallback SHALL activate
- FOR ALL parsing attempts, total time SHALL be < 100ms

### Property 7: Safety Override Correctness
**Validates:** Requirement 11
- FOR ALL outputs with risk_score > 70, final decision SHALL be BLOCK
- FOR ALL outputs with risk_score <= 30 and decision=BLOCK, final decision SHALL be ALLOW
- FOR ALL outputs with invalid decision values, final decision SHALL be BLOCK
- FOR ALL outputs, final risk_score SHALL be in range [0, 100]

### Property 8: Graceful Degradation
**Validates:** Requirement 12
- FOR ALL error conditions (Ollama unavailable, timeout, parse failure, circuit open), the system SHALL return a valid governance decision
- FOR ALL error conditions, the system SHALL NOT raise unhandled exceptions
- FOR ALL error conditions, the system SHALL log the error with appropriate severity

### Property 9: OpenAI Dependency Absence
**Validates:** Requirement 13
- FOR ALL Python files in the codebase, no file SHALL contain `import openai` or `from openai`
- FOR ALL Python files in the codebase, no file SHALL contain `from langchain_openai`
- THE requirements.txt file SHALL NOT contain `openai` or `langchain-openai`

### Property 10: Backward Compatibility Preservation
**Validates:** Requirement 14
- FOR ALL existing API endpoints, response format SHALL match v4.0 schema
- FOR ALL agent executions, all 15 pipeline steps SHALL execute in order
- FOR ALL existing unit tests, tests SHALL pass without modification

### Property 11: Performance Bounds
**Validates:** Requirement 15
- FOR ALL agent executions, p95 response time SHALL be < 2000ms
- FOR ALL LLM logging operations, completion time SHALL be < 50ms
- FOR ALL RAG retrievals with <= 1000 policies, completion time SHALL be < 200ms
- FOR ALL PII redactions with <= 10000 characters, completion time SHALL be < 10ms

### Property 12: Round-Trip Policy Embedding
**Validates:** Requirements 3, 4, 5
- FOR ALL policies with embeddings, retrieving the policy by its own text SHALL return similarity_score >= 0.95
- FOR ALL policy updates, the new embedding SHALL differ from the old embedding
- FOR ALL policy deletions, the corresponding embedding SHALL be deleted

### Property 13: Input Sanitization Idempotence
**Validates:** Requirement 8
- FOR ALL inputs, sanitize(sanitize(input)) SHALL equal sanitize(input)
- FOR ALL sanitized inputs, no null bytes SHALL be present
- FOR ALL sanitized inputs, no control characters (except \n, \r, \t) SHALL be present

### Property 14: Rate Limiter Sliding Window
**Validates:** Requirement 9
- FOR ALL agents, request count SHALL reset after 60 seconds
- FOR ALL agents making 50 requests at t=0 and 50 requests at t=30, request 101 at t=59 SHALL be rate limited
- FOR ALL agents making 50 requests at t=0 and 50 requests at t=61, no requests SHALL be rate limited

### Property 15: Circuit Breaker State Transitions
**Validates:** Requirement 14 (preserving existing behavior)
- FOR ALL sequences of 3 consecutive failures, circuit state SHALL transition to OPEN
- FOR ALL OPEN circuits after 60 seconds, circuit state SHALL transition to HALF_OPEN
- FOR ALL HALF_OPEN circuits with successful call, circuit state SHALL transition to CLOSED
- FOR ALL HALF_OPEN circuits with failed call, circuit state SHALL transition to OPEN

