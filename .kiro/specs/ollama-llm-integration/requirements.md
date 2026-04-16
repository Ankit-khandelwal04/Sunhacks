# Requirements Document

## Introduction

This document specifies the requirements for migrating the AI Governance & Observability Platform (v4.0) from OpenAI's GPT-3.5-turbo to local LLMs using Ollama. The migration eliminates external API dependencies while preserving all v4.0 governance features including IAM, injection detection, memory integrity, risk scoring, policy enforcement, drift detection, and observability.

The system must operate fully offline with robust fallback mechanisms, comprehensive error handling, and performance optimization through caching and circuit breaker patterns.

## Glossary

- **Ollama_Service**: The centralized service managing all Ollama API interactions with reliability features (circuit breaker, retry logic, caching)
- **Main_Agent**: The LangGraph-based governance agent that evaluates actions using LLM or local fallback mode
- **Agent_Service**: The 15-step governance pipeline orchestrator that coordinates all v4.0 features
- **Circuit_Breaker**: A reliability pattern that prevents cascading failures by tracking failure rates and temporarily disabling failing services
- **LLM**: Large Language Model (local LLaMA 3 model served by Ollama)
- **Embedding_Service**: Service that generates vector embeddings for RAG-based policy retrieval
- **Fallback_Mode**: Deterministic local keyword-based scoring used when Ollama is unavailable
- **RAG**: Retrieval-Augmented Generation - technique to inject relevant policies into LLM prompts
- **Governance_Pipeline**: The 15-step process including IAM, injection detection, memory integrity, risk scoring, policy enforcement, drift detection, prediction, sandbox, compliance, trust, cost, alerts, and audit
- **PII**: Personally Identifiable Information (emails, phone numbers, SSNs)

## Requirements

### Requirement 1: Ollama Integration

**User Story:** As a platform operator, I want to replace OpenAI with local Ollama LLMs, so that the system operates fully offline without external API dependencies.

#### Acceptance Criteria

1. THE Ollama_Service SHALL connect to Ollama server at localhost:11434
2. WHEN Ollama is available, THE Main_Agent SHALL use the llama3 model for governance decisions
3. IF Ollama is unavailable, THEN THE System SHALL activate Fallback_Mode and continue processing
4. WHERE environment variables are configured, THE Ollama_Service SHALL use those values instead of defaults
5. THE System SHALL remove all OpenAI API imports and dependencies from the codebase

### Requirement 2: Reliability and Fault Tolerance

**User Story:** As a platform operator, I want robust error handling and fallback mechanisms, so that the system remains available even when Ollama fails.

#### Acceptance Criteria

1. WHEN an Ollama API call fails, THE Ollama_Service SHALL retry up to 3 times with exponential backoff (1s, 2s, 4s)
2. IF all retries are exhausted, THEN THE System SHALL activate Fallback_Mode
3. WHEN an Ollama API call times out after 30 seconds, THE Ollama_Service SHALL cancel the request and activate Fallback_Mode
4. THE Ollama_Service SHALL log all failures with error type, message, and retry count to the llm_logs table
5. THE Circuit_Breaker SHALL track failure rates and prevent cascading failures

### Requirement 3: Model Configuration

**Us
---

## Requirement 3

**User Story:** As a developer, I want to replace ChatOpenAI with Ollama in LangChain, so that the agent uses local LLMs instead of OpenAI.

### Acceptance Criteria

1. WHEN the agent initializes THEN the system SHALL use langchain_community.llms.Ollama instead of ChatOpenAI
2. WHEN creating the ReAct agent THEN the system SHALL pass the Ollama LLM instance to create_react_agent
3. WHEN the agent runs THEN the system SHALL use the configured Ollama model (default: llama3)
4. WHEN Ollama is unavailable THEN the system SHALL fall back to local deterministic mode without crashing

---

## Requirement 4

**User Story:** As a developer, I want all OpenAI API calls removed, so that the platform has zero external API dependencies.

### Acceptance Criteria

1. WHEN the codebase is scanned THEN the system SHALL contain no imports of langchain_openai.ChatOpenAI
2. WHEN the platform runs THEN the system SHALL not require OPENAI_API_KEY environment variable
3. WHEN environment variables are checked THEN the system SHALL use OLLAMA_BASE_URL and OLLAMA_MODEL instead of OpenAI keys
4. WHEN the health endpoint is called THEN the system SHALL report "ollama" as the LLM provider

---

## Requirement 5

**User Story:** As a developer, I want standardized prompt structures with JSON output, so that LLM responses are consistent and parseable.

### Acceptance Criteria

1. WHEN sending prompts to Ollama THEN the system SHALL use a structured template with clear sections (Context, Task, Output Format, Constraints)
2. WHEN requesting LLM output THEN the system SHALL explicitly instruct the model to return valid JSON
3. WHEN the prompt is constructed THEN the system SHALL include examples of expected JSON structure
4. WHEN the model is llama3 THEN the system SHALL use appropriate prompt formatting for LLaMA models

---

## Requirement 6

**User Story:** As a developer, I want robust JSON output parsing, so that malformed LLM responses don't crash the system.

### Acceptance Criteria

1. WHEN parsing LLM output THEN the system SHALL extract JSON from markdown code blocks (```json...```)
2. WHEN JSON parsing fails THEN the system SHALL attempt regex extraction of JSON objects
3. WHEN all parsing attempts fail THEN the system SHALL fall back to deterministic local mode
4. WHEN partial JSON is detected THEN the system SHALL log a warning and use fallback
5. WHEN JSON is successfully parsed THEN the system SHALL validate required fields (decision, risk_score, reason)

---

## Requirement 7

**User Story:** As a security engineer, I want a safety enforcement layer, so that LLM outputs are never trusted blindly.

### Acceptance Criteria

1. WHEN LLM returns a decision THEN the system SHALL validate the decision is one of: ALLOW, WARN, BLOCK
2. WHEN LLM returns a risk_score THEN the system SHALL clamp it to the range [0, 100]
3. WHEN risk_score > 70 THEN the system SHALL override decision to BLOCK regardless of LLM output
4. WHEN risk_score ≤ 30 THEN the system SHALL override decision to ALLOW if LLM said BLOCK
5. WHEN LLM output is invalid THEN the system SHALL fall back to deterministic scoring

---

## Requirement 8

**User Story:** As a platform administrator, I want performance optimization, so that LLM calls are fast and resource-efficient.

### Acceptance Criteria

1. WHEN the same prompt is sent within 5 minutes THEN the system SHALL return cached results (LRU cache, max 100 entries)
2. WHEN Ollama supports streaming THEN the system SHALL use streaming responses for faster time-to-first-token
3. WHEN selecting models THEN the system SHALL prefer quantized models (Q4_K_M) for speed
4. WHEN monitoring performance THEN the system SHALL log LLM call duration in milliseconds
5. WHEN cache is full THEN the system SHALL evict least recently used entries

---

## Requirement 9

**User Story:** As a developer, I want a fallback mechanism with circuit breaker, so that the system remains available when Ollama fails.

### Acceptance Criteria

1. WHEN Ollama fails 3 consecutive times THEN the system SHALL open the circuit breaker
2. WHEN the circuit breaker is open THEN the system SHALL use deterministic local mode for 60 seconds
3. WHEN 60 seconds elapse THEN the system SHALL attempt one Ollama call (half-open state)
4. WHEN the half-open call succeeds THEN the system SHALL close the circuit breaker
5. WHEN the half-open call fails THEN the system SHALL reopen the circuit for another 60 seconds

---

## Requirement 10

**User Story:** As a security engineer, I want sandbox testing for WARN-range actions, so that risky actions are validated before execution.

### Acceptance Criteria

1. WHEN risk_score is between 31-70 THEN the system SHALL execute the action in sandbox mode
2. WHEN sandbox execution succeeds THEN the system SHALL log the sandbox result
3. WHEN sandbox execution fails THEN the system SHALL escalate decision to BLOCK
4. WHEN sandbox is unavailable THEN the system SHALL proceed with WARN decision and log a warning
5. WHEN sandbox_mode=False in request THEN the system SHALL skip sandbox execution

---

## Requirement 11

**User Story:** As a platform administrator, I want comprehensive logging and observability, so that I can monitor LLM performance and failures.

### Acceptance Criteria

1. WHEN an LLM call is made THEN the system SHALL log: timestamp, model, prompt_length, response_time_ms, success/failure
2. WHEN an LLM call fails THEN the system SHALL log: error_type, error_message, retry_count, fallback_triggered
3. WHEN the circuit breaker state changes THEN the system SHALL log: old_state, new_state, reason, timestamp
4. WHEN cache is used THEN the system SHALL log: cache_hit, cache_key, cache_age_seconds
5. WHEN a new LLM log entry is created THEN the system SHALL store it in the llm_logs table

---

## Requirement 12

**User Story:** As a platform administrator, I want model selection capabilities, so that I can choose the best model for my use case.

### Acceptance Criteria

1. WHEN the platform starts THEN the system SHALL support models: llama3, mistral, phi3, gemma
2. WHEN OLLAMA_MODEL is set THEN the system SHALL use the specified model
3. WHEN OLLAMA_MODEL is not set THEN the system SHALL default to llama3
4. WHEN a model is unavailable THEN the system SHALL log an error and fall back to local mode
5. WHEN /api/v1/llm/models is called THEN the system SHALL return a list of available Ollama models

---

## Requirement 13

**User Story:** As a developer, I want local embedding support, so that I can implement RAG without external APIs.

### Acceptance Criteria

1. WHEN embeddings are needed THEN the system SHALL use Ollama's nomic-embed-text model
2. WHEN embedding a document THEN the system SHALL return a vector of dimension 768
3. WHEN embedding fails THEN the system SHALL log an error and return None
4. WHEN multiple documents are embedded THEN the system SHALL batch requests for efficiency
5. WHEN embeddings are generated THEN the system SHALL cache them with document hash as key

---

## Requirement 14

**User Story:** As a developer, I want RAG support for policy documents, so that the LLM can reference policy context.

### Acceptance Criteria

1. WHEN a policy is added THEN the system SHALL generate embeddings for the policy text
2. WHEN evaluating an action THEN the system SHALL retrieve top-3 most relevant policies by cosine similarity
3. WHEN relevant policies are found THEN the system SHALL inject them into the LLM prompt context
4. WHEN no relevant policies are found THEN the system SHALL proceed without policy context
5. WHEN RAG is disabled THEN the system SHALL skip embedding and retrieval steps

---

## Requirement 15

**User Story:** As a developer, I want integration testing, so that I can verify Ollama integration works correctly.

### Acceptance Criteria

1. WHEN integration tests run THEN the system SHALL test: Ollama connection, model loading, prompt execution, JSON parsing
2. WHEN testing fallback THEN the system SHALL simulate Ollama failures and verify local mode activation
3. WHEN testing circuit breaker THEN the system SHALL verify circuit opens after 3 failures
4. WHEN testing caching THEN the system SHALL verify cache hits for duplicate prompts
5. WHEN tests complete THEN the system SHALL generate a test report with pass/fail status

---

## Requirement 16

**User Story:** As a platform administrator, I want documentation and configuration, so that I can deploy and configure Ollama integration.

### Acceptance Criteria

1. WHEN reading documentation THEN the system SHALL provide: installation guide, configuration reference, troubleshooting guide
2. WHEN configuring THEN the system SHALL document all environment variables: OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT
3. WHEN troubleshooting THEN the system SHALL provide common error messages and solutions
4. WHEN deploying THEN the system SHALL provide Docker Compose configuration with Ollama service
5. WHEN migrating THEN the system SHALL provide a migration checklist from OpenAI to Ollama

---

## Requirement 17

**User Story:** As a platform administrator, I want governance feature preservation, so that all v4.0 features continue to work with Ollama.

### Acceptance Criteria

1. WHEN using Ollama THEN the system SHALL preserve: IAM checks, injection detection, memory integrity, risk scoring, policy enforcement
2. WHEN using Ollama THEN the system SHALL preserve: drift detection, predictive forecasting, sandbox execution, compliance mapping
3. WHEN using Ollama THEN the system SHALL preserve: trust scoring, cost monitoring, alert triggering, audit logging
4. WHEN comparing v4.0 features THEN the system SHALL have 100% feature parity between OpenAI and Ollama modes
5. WHEN running governance pipeline THEN the system SHALL execute all 15 pipeline steps regardless of LLM provider

---

## Requirement 18

**User Story:** As a platform administrator, I want production readiness, so that Ollama integration is reliable in production environments.

### Acceptance Criteria

1. WHEN /health is called THEN the system SHALL include: ollama_status, ollama_model, circuit_breaker_state, cache_size
2. WHEN circuit breaker is open THEN the system SHALL report degraded health status
3. WHEN Ollama is unavailable THEN the system SHALL report healthy status with fallback mode active
4. WHEN graceful shutdown occurs THEN the system SHALL close Ollama connections and flush caches
5. WHEN startup fails THEN the system SHALL log detailed error messages and continue in fallback mode

---

## Requirement 19

**User Story:** As a security engineer, I want security and privacy features, so that sensitive data is protected.

### Acceptance Criteria

1. WHEN sending prompts to Ollama THEN the system SHALL sanitize inputs to remove PII (emails, phone numbers, SSNs)
2. WHEN rate limiting is enabled THEN the system SHALL limit requests to 100 per minute per agent_id
3. WHEN PII is detected THEN the system SHALL redact it with [REDACTED] placeholders
4. WHEN Ollama URL is configured THEN the system SHALL validate it is localhost or a trusted internal IP
5. WHEN logging LLM calls THEN the system SHALL not log full prompts if they contain sensitive keywords

---

## Requirement 20

**User Story:** As a platform administrator, I want cost and resource monitoring, so that I can track Ollama resource usage.

### Acceptance Criteria

1. WHEN an LLM call completes THEN the system SHALL record: tokens_used, response_time_ms, model_name
2. WHEN /api/v1/llm/logs is called THEN the system SHALL return: total_calls, avg_response_time, cache_hit_rate, fallback_rate
3. WHEN monitoring resources THEN the system SHALL track: CPU usage, memory usage, disk I/O for Ollama process
4. WHEN resource limits are exceeded THEN the system SHALL log a warning and trigger alerts
5. WHEN generating reports THEN the system SHALL include: LLM call volume, performance trends, error rates

---

## Success Criteria

1. Zero external API dependencies (no OpenAI API calls)
2. 100% feature parity with v4.0 governance capabilities
3. Graceful fallback to deterministic mode when Ollama is unavailable
4. Response time < 2 seconds for 95th percentile LLM calls
5. Circuit breaker prevents cascading failures
6. Comprehensive logging and observability
7. Production-ready with health checks and monitoring
8. Security features (PII redaction, rate limiting, input sanitization)
9. Integration tests with >90% coverage
10. Complete documentation and deployment guides

---

## Non-Functional Requirements

### Performance
- LLM response time: < 2s (p95)
- Cache hit rate: > 50% for repeated queries
- Fallback activation: < 100ms

### Reliability
- Circuit breaker prevents cascading failures
- Graceful degradation to local mode
- 99.9% uptime with fallback mode

### Security
- PII redaction for sensitive data
- Rate limiting (100 req/min per agent)
- Localhost-only Ollama connections

### Scalability
- Support 1000+ requests per minute
- LRU cache with 100 entry limit
- Efficient batch embedding for RAG

---

## Dependencies

- Ollama (>= 0.1.0) installed on host system
- langchain-community (>= 0.0.20) for Ollama integration
- Python 3.10+
- SQLite for audit logs and LLM logs
- Existing v4.0 governance services (IAM, injection detector, risk engine, etc.)

---

## Migration Path

1. Install Ollama and pull llama3 model
2. Add ollama_service.py with retry logic and circuit breaker
3. Replace ChatOpenAI with Ollama in main_agent.py
4. Update agent_service.py to use ollama_service
5. Add embedding_service.py for local embeddings
6. Create llm_logs table in SQLite
7. Update /health endpoint with Ollama status
8. Add /api/v1/llm/logs and /api/v1/llm/models endpoints
9. Run integration tests
10. Update documentation and deployment guides

---

## Out of Scope

- Fine-tuning custom models (use pre-trained Ollama models)
- Multi-GPU support (single GPU or CPU only)
- Model quantization (use pre-quantized Ollama models)
- Distributed Ollama deployment (single instance only)
- Real-time model switching (requires restart)
