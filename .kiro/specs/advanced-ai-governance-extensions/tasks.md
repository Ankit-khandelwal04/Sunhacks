# Implementation Plan: Advanced AI Governance Extensions

## Overview

This implementation plan extends the AI Governance & Observability Platform v4.0 with five critical capabilities:

1. **Comprehensive LLM Observability**: Database-backed logging of all LLM interactions
2. **RAG-Based Policy Intelligence**: Semantic policy retrieval using embeddings
3. **Security Hardening**: PII detection/redaction, rate limiting, input sanitization
4. **Robust JSON Parsing**: Multi-strategy parser with fallback mechanisms
5. **Complete Offline Operation**: Removal of all OpenAI dependencies

All tasks build incrementally on the existing 15-step governance pipeline while maintaining 100% backward compatibility.

## Tasks

- [x] 1. Database Schema and Models Setup
  - [x] 1.1 Create LLMLog model for comprehensive LLM call logging
    - Create `backend/app/models/llm_log.py` with SQLAlchemy model
    - Define fields: id, timestamp, agent_id, model, prompt_text, prompt_length, response_text, response_time_ms, success, error_type, error_message, retry_count, cache_hit, fallback_triggered, circuit_breaker_state, tokens_used, decision, risk_score, session_id, chain_id
    - Add indexes on timestamp, agent_id, success, session_id, chain_id
    - _Requirements: 1.1, 1.6_
  
  - [x] 1.2 Create PolicyEmbedding model for RAG storage
    - Create `backend/app/models/policy_embedding.py` with SQLAlchemy model
    - Define fields: id, policy_id (FK to nl_policies.id), embedding (BLOB), embedding_model, created_at
    - Add foreign key constraint with CASCADE delete
    - Add index on policy_id
    - _Requirements: 4.1, 4.2, 4.3, 4.4_
  
  - [x] 1.3 Update NLPolicy model with embedding relationship
    - Modify `backend/app/models/policy.py` to add one-to-one relationship to PolicyEmbedding
    - Add cascade delete configuration
    - _Requirements: 4.5, 4.6_
  
  - [x] 1.4 Create database migration script
    - Create Alembic migration for llm_logs and policy_embeddings tables
    - Test migration on clean database
    - Verify indexes are created correctly
    - _Requirements: 1.1, 4.1_
  
  - [x] 1.5 Update database initialization
    - Update `backend/app/db/init_db.py` to include new models
    - Update `backend/app/db/base.py` imports
    - _Requirements: 1.1, 4.1_

- [x] 2. Core Service Implementation - LLM Logger
  - [x] 2.1 Implement LLMLogger service
    - Create `backend/app/services/llm_logger.py`
    - Implement async log_call() method with all metadata fields
    - Implement token calculation from prompt/response lengths
    - Add graceful error handling for database write failures
    - Implement retry logic (one retry on failure)
    - Ensure logging completes within 50ms target
    - _Requirements: 1.2, 1.3, 1.4, 1.5, 1.8, 1.9, 1.10_
  
  - [x] 2.2 Implement LLMLogger query methods
    - Implement get_logs() with filtering by agent_id, timestamp range, success status
    - Add pagination support (limit, offset)
    - Implement get_metrics() for aggregated statistics
    - Calculate: total_calls, success_rate, average_response_time, p95_response_time, cache_hit_rate, fallback_rate
    - Add error_breakdown and decision_breakdown
    - _Requirements: 1.7, 2.3, 2.4_
  
  - [x] 2.3 Integrate LLMLogger with OllamaService
    - Modify `backend/app/services/ollama_service.py` to call LLMLogger.log_call() after each LLM request
    - Pass all required metadata (circuit_breaker_state, cache_hit, retry_count, etc.)
    - Ensure logging is non-blocking (async)
    - Handle logging failures gracefully without blocking LLM responses
    - _Requirements: 1.2, 1.9, 1.10_

- [x] 3. Core Service Implementation - Embedding Service
  - [x] 3.1 Implement EmbeddingService
    - Create `backend/app/services/embedding_service.py`
    - Implement embed_text() using Ollama's nomic-embed-text model
    - Validate 768-dimensional vector output
    - Implement embedding caching with document hash keys
    - Add error handling returning None on failure
    - Log embedding generation time
    - _Requirements: 3.1, 3.2, 3.5, 3.8, 3.9, 3.10_
  
  - [x] 3.2 Implement batch embedding and similarity methods
    - Implement embed_batch() with configurable batch size (default: 10)
    - Implement compute_similarity() for cosine similarity calculation
    - Normalize vectors and clamp results to [0.0, 1.0]
    - _Requirements: 3.3, 3.4, 3.6, 3.7_

- [x] 4. Core Service Implementation - RAG Engine
  - [x] 4.1 Implement RAGEngine service
    - Create `backend/app/services/rag_engine.py`
    - Implement find_similar_policies() with top-k retrieval
    - Generate query embedding and compute similarities against all policy embeddings
    - Filter by similarity threshold (default: 0.5)
    - Sort by similarity descending and return top-k
    - Implement result caching with 5-minute TTL
    - Ensure retrieval completes within 200ms for 1000 policies
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 5.10_
  
  - [x] 4.2 Implement RAG prompt building
    - Implement build_governance_prompt() with optional RAG injection
    - Inject top-3 similar policies into prompt CONTEXT section
    - Format policies with similarity scores
    - Enforce max_tokens limit (default: 4096)
    - Truncate policy text if needed to fit token limits
    - Handle RAG failures gracefully (fallback to default prompt)
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8, 6.9, 6.10_
  
  - [x] 4.3 Implement policy embedding generation on policy creation/update
    - Create helper function to generate and store embeddings when policies are added
    - Update embeddings when policies are modified
    - Handle embedding generation failures gracefully
    - _Requirements: 4.2, 4.5, 4.10_

- [x] 5. Core Service Implementation - Security Services
  - [x] 5.1 Implement PIIRedactor service
    - Create `backend/app/services/pii_redactor.py`
    - Define regex patterns for email, phone, credit card, SSN detection
    - Implement detect_pii() to count PII instances
    - Implement redact_pii() to replace PII with redaction tokens
    - Support enable/disable via OLLAMA_ENABLE_PII_REDACTION env var
    - Ensure redaction completes within 10ms for 10k characters
    - Log redaction counts
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.9, 7.10_
  
  - [x] 5.2 Implement InputSanitizer service
    - Create `backend/app/services/input_sanitizer.py`
    - Remove null bytes and control characters (except \n, \r, \t)
    - Detect SQL injection patterns and apply +30 risk penalty
    - Detect command injection patterns and apply +30 risk penalty
    - Limit input length to 50,000 characters with truncation
    - Normalize Unicode characters
    - Ensure sanitization completes within 20ms for 50k characters
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8, 8.9, 8.10_
  
  - [x] 5.3 Implement RateLimiter service
    - Create `backend/app/services/rate_limiter.py`
    - Implement sliding window algorithm (100 requests/60 seconds per agent)
    - Implement check_limit() returning (allowed, retry_after)
    - Store request history in memory with agent_id keys
    - Implement automatic cleanup when memory exceeds 10MB
    - Ensure rate check completes within 5ms
    - Support configuration via OLLAMA_RATE_LIMIT env var
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.5, 9.7, 9.8, 9.9, 9.10_

- [x] 6. Core Service Implementation - JSON Parser
  - [x] 6.1 Implement JSONParser service
    - Create `backend/app/services/json_parser.py`
    - Implement Strategy 1: Direct json.loads()
    - Implement Strategy 2: Extract from markdown code blocks
    - Implement Strategy 3: Regex extraction of JSON objects
    - Implement Strategy 4: Fix common JSON errors (trailing commas, unquoted keys, unclosed braces)
    - Return tuple of (parsed_dict, strategy_used)
    - Log which strategy succeeded
    - Ensure parsing completes within 100ms for 10k characters
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9, 10.10_
  
  - [x] 6.2 Implement OutputValidator service
    - Create `backend/app/services/output_validator.py`
    - Validate decision field is one of: ALLOW, WARN, BLOCK
    - Validate risk_score is integer in [0, 100]
    - Implement safety override: risk_score > 70 → BLOCK
    - Implement safety override: risk_score ≤ 30 AND BLOCK → ALLOW
    - Validate reason field is non-empty string
    - Log all safety overrides to audit trail with severity HIGH
    - Ensure validation completes within 10ms
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8, 11.9, 11.10_

- [x] 7. Checkpoint - Core Services Complete
  - Verify all services are implemented and pass unit tests
  - Test each service independently with mock data
  - Ensure all performance targets are met
  - Ask the user if questions arise

- [x] 8. API Endpoints Implementation
  - [x] 8.1 Create LLM API routes
    - Create `backend/app/api/routes/llm.py` with router
    - Implement GET /api/v1/llm/logs endpoint with filtering and pagination
    - Implement GET /api/v1/llm/metrics endpoint for aggregated statistics
    - Implement GET /api/v1/llm/models endpoint to list available Ollama models
    - Implement POST /api/v1/llm/circuit/reset endpoint for manual circuit breaker reset
    - Add proper request/response schemas
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.9, 2.10_
  
  - [x] 8.2 Update health endpoint
    - Modify existing /health endpoint in `backend/app/main.py` or system routes
    - Add ollama_available, ollama_model, circuit_breaker_state fields
    - Return status "degraded" when circuit breaker is OPEN
    - _Requirements: 2.7, 2.8_
  
  - [x] 8.3 Register new routes
    - Update `backend/app/main.py` to include llm router
    - Test all endpoints with curl or Postman
    - _Requirements: 2.1-2.10_

- [x] 9. Pipeline Integration - Input Validation (Step 1)
  - [x] 9.1 Integrate InputSanitizer into agent pipeline
    - Modify `backend/app/services/agent_service.py` Step 1
    - Apply input sanitization before other validations
    - Track injection detection penalties in risk score
    - _Requirements: 8.1-8.10, 14.1_
  
  - [x] 9.2 Integrate PIIRedactor into agent pipeline
    - Add PII redaction after input sanitization in Step 1
    - Apply redaction to all prompts before LLM calls
    - Log redaction counts to audit trail
    - _Requirements: 7.1-7.10, 14.1_
  
  - [x] 9.3 Integrate RateLimiter into agent pipeline
    - Add rate limit check at beginning of Step 1
    - Return HTTP 429 with Retry-After header if limit exceeded
    - Log violations to audit trail
    - _Requirements: 9.1-9.10, 14.1_

- [x] 10. Pipeline Integration - RAG Enhancement (Steps 5-6)
  - [x] 10.1 Integrate RAG into Core Risk Engine (Step 5)
    - Modify Step 5 in `backend/app/services/agent_service.py`
    - Use RAGEngine.build_governance_prompt() when OLLAMA_ENABLE_RAG=true
    - Inject top-3 similar policies into LLM prompts
    - Handle RAG failures gracefully (fallback to default prompt)
    - _Requirements: 6.1-6.10, 14.1_
  
  - [x] 10.2 Integrate RAG into NL Policy Evaluation (Step 6)
    - Modify Step 6 to use RAGEngine.find_similar_policies()
    - Replace keyword matching with semantic similarity search
    - Maintain backward compatibility when RAG is disabled
    - _Requirements: 5.1-5.10, 14.1_

- [x] 11. Pipeline Integration - Decision Engine (Step 7)
  - [x] 11.1 Integrate JSONParser into Decision Engine
    - Modify Step 7 in `backend/app/services/agent_service.py`
    - Replace direct json.loads() with JSONParser.parse()
    - Log which parsing strategy succeeded
    - Activate local fallback if all strategies fail
    - _Requirements: 10.1-10.10, 14.1_
  
  - [x] 11.2 Integrate OutputValidator into Decision Engine
    - Add output validation after JSON parsing in Step 7
    - Apply safety overrides for risk_score thresholds
    - Log all overrides to audit trail
    - _Requirements: 11.1-11.10, 14.1_

- [x] 12. Error Handling and Graceful Degradation
  - [x] 12.1 Implement graceful error recovery for all services
    - Ensure Ollama unavailable → local deterministic mode
    - Ensure LLM timeout → local deterministic mode
    - Ensure JSON parsing failure → local deterministic mode
    - Ensure circuit breaker OPEN → local deterministic mode
    - Ensure database write failures → log and continue
    - Ensure embedding generation failures → skip RAG and continue
    - Ensure rate limiting failures → log and allow request
    - Ensure PII redaction failures → log and continue without redaction
    - _Requirements: 12.1, 12.2, 12.3, 12.4, 12.5, 12.6, 12.7, 12.8, 12.9, 12.10_
  
  - [x] 12.2 Add comprehensive error logging
    - Ensure all errors logged with severity levels
    - Add correlation IDs for request tracing
    - Log performance metrics for each pipeline step
    - _Requirements: 17.3, 17.4, 17.5_

- [x] 13. Checkpoint - Pipeline Integration Complete
  - Test complete agent execution with all extensions enabled
  - Verify all 15 pipeline steps execute correctly
  - Test error scenarios and graceful degradation
  - Verify backward compatibility with existing tests
  - Ask the user if questions arise

- [x] 14. OpenAI Dependency Removal
  - [x] 14.1 Remove OpenAI imports and dependencies
    - Search codebase for `import openai` and `from openai`
    - Search codebase for `from langchain_openai`
    - Remove all OpenAI-related code
    - Remove openai and langchain-openai from requirements.txt
    - Remove OPENAI_API_KEY from .env.example
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6_
  
  - [x] 14.2 Update documentation
    - Update README.md to document Ollama as sole LLM provider
    - Remove all OpenAI references from documentation
    - Add verification test that searches for openai imports
    - _Requirements: 13.7, 13.8, 13.9, 13.10_

- [x] 15. Configuration and Environment Variables
  - [x] 15.1 Update .env.example with new configuration
    - Add OLLAMA_ENABLE_RAG (default: true)
    - Add OLLAMA_EMBEDDING_MODEL (default: nomic-embed-text)
    - Add OLLAMA_ENABLE_PII_REDACTION (default: true)
    - Add OLLAMA_RATE_LIMIT (default: 100)
    - Add OLLAMA_RATE_WINDOW (default: 60)
    - Document all new environment variables
    - _Requirements: 3.9, 6.6, 7.8, 9.5, 18.2_
  
  - [x] 15.2 Update configuration loading
    - Ensure all new env vars are loaded in config.py
    - Add validation for configuration values
    - _Requirements: 18.2_

- [ ] 16. Testing - Unit Tests
  - [ ]* 16.1 Write unit tests for LLMLogger
    - Test log_call() with all metadata fields
    - Test get_logs() with various filters
    - Test get_metrics() calculations
    - Test database write failure handling
    - Target >90% code coverage
    - _Requirements: 16.1_
  
  - [ ]* 16.2 Write unit tests for EmbeddingService
    - Test embed_text() with valid input
    - Test embed_batch() with multiple texts
    - Test compute_similarity() calculations
    - Test caching behavior
    - Test error handling (Ollama unavailable)
    - Target >90% code coverage
    - _Requirements: 16.2_
  
  - [ ]* 16.3 Write unit tests for RAGEngine
    - Test find_similar_policies() with various queries
    - Test similarity threshold filtering
    - Test top-k retrieval
    - Test build_governance_prompt() with RAG enabled/disabled
    - Test token limit enforcement
    - Test caching behavior
    - Target >90% code coverage
    - _Requirements: 16.3_
  
  - [ ]* 16.4 Write unit tests for PIIRedactor
    - Test detection of emails, phones, credit cards, SSNs
    - Test redaction with all PII types
    - Test enable/disable configuration
    - Test performance (10ms for 10k chars)
    - Target >90% code coverage
    - _Requirements: 16.4_
  
  - [ ]* 16.5 Write unit tests for RateLimiter
    - Test sliding window algorithm
    - Test rate limit enforcement (100 requests/60s)
    - Test retry-after calculation
    - Test memory cleanup
    - Test performance (5ms per check)
    - Target >90% code coverage
    - _Requirements: 16.5_
  
  - [ ]* 16.6 Write unit tests for JSONParser
    - Test all 4 parsing strategies
    - Test strategy fallback sequence
    - Test with valid JSON, markdown blocks, malformed JSON
    - Test performance (100ms for 10k chars)
    - Target >90% code coverage
    - _Requirements: 16.6_
  
  - [ ]* 16.7 Write unit tests for OutputValidator
    - Test decision validation
    - Test risk_score validation and clamping
    - Test safety overrides (risk_score > 70, risk_score ≤ 30)
    - Test reason validation
    - Test audit trail logging
    - Target >90% code coverage
    - _Requirements: 16.6_

- [ ] 17. Testing - Integration Tests
  - [ ]* 17.1 Write integration test for complete agent pipeline
    - Test agent execution with all extensions enabled
    - Test with Ollama available and unavailable
    - Test error scenarios and graceful degradation
    - Verify all 15 pipeline steps execute
    - _Requirements: 16.7_
  
  - [ ]* 17.2 Write integration test for API endpoints
    - Test all new LLM API endpoints
    - Test health endpoint with circuit breaker states
    - Test error responses
    - _Requirements: 16.7_

- [ ] 18. Testing - Property-Based Tests
  - [ ]* 18.1 Write property test for JSONParser
    - Use hypothesis to generate various JSON inputs
    - Test that valid JSON always parses with Strategy 1
    - Test that malformed JSON either parses or returns None
    - Test parsing time is always < 100ms
    - _Requirements: 16.8_
  
  - [ ]* 18.2 Write property test for PIIRedactor
    - Use hypothesis to generate text with PII
    - Test that all PII matching regex is redacted
    - Test that redaction is idempotent
    - Test redaction time is always < 10ms for 10k chars
    - _Requirements: 16.9_

- [ ] 19. Testing - Backward Compatibility
  - [ ]* 19.1 Run all existing v4.0 unit tests
    - Ensure all 40 existing tests pass without modification
    - Verify no breaking changes to existing functionality
    - _Requirements: 14.10, 16.10_
  
  - [ ]* 19.2 Test with Ollama unavailable
    - Verify system operates in local fallback mode
    - Verify all tests pass with Ollama disabled
    - _Requirements: 16.10_

- [ ] 20. Checkpoint - Testing Complete
  - Verify all unit tests pass with >90% coverage
  - Verify all integration tests pass
  - Verify all property-based tests pass
  - Verify backward compatibility maintained
  - Ask the user if questions arise

- [ ] 21. Monitoring and Observability
  - [x] 21.1 Implement Prometheus metrics endpoint
    - Create /metrics endpoint with Prometheus-compatible format
    - Track metrics: llm_calls_total, llm_calls_success_rate, llm_response_time_seconds, cache_hit_rate, circuit_breaker_state, rag_retrieval_time_seconds, pii_redactions_total, rate_limit_violations_total
    - _Requirements: 17.1, 17.2_
  
  - [x] 21.2 Implement system status endpoint
    - Create GET /api/v1/system/status endpoint
    - Return: ollama_status, database_status, cache_status, circuit_breaker_state, active_agents, requests_per_minute
    - _Requirements: 17.6, 17.7_
  
  - [x] 21.3 Configure log rotation
    - Set up log rotation when files exceed 100MB
    - Configure log level via LOG_LEVEL env var
    - _Requirements: 17.9, 17.10_

- [ ] 22. Documentation
  - [ ] 22.1 Update README.md
    - Add installation instructions for all extensions
    - Document new environment variables
    - Document new API endpoints
    - Add architecture diagrams for new components
    - _Requirements: 18.1, 18.2, 18.3, 18.8_
  
  - [ ] 22.2 Create component documentation
    - Document RAGEngine architecture and usage
    - Document PII redaction patterns and extension guide
    - Document JSONParser fallback strategies
    - Document performance tuning recommendations
    - Add troubleshooting guide for common issues
    - _Requirements: 18.4, 18.5, 18.6, 18.7, 18.9_
  
  - [ ] 22.3 Create code examples
    - Add code examples for using each new service
    - Add examples for API endpoint usage
    - _Requirements: 18.10_

- [ ] 23. Performance Validation
  - [ ] 23.1 Run performance benchmarks
    - Verify p95 response time < 2 seconds for agent execution
    - Verify LLM logging < 50ms per call
    - Verify RAG retrieval < 200ms for 1000 policies
    - Verify PII redaction < 10ms for 10k characters
    - Verify input sanitization < 20ms for 50k characters
    - Verify rate limiting < 5ms per check
    - Verify JSON parsing < 100ms for 10k characters
    - Verify output validation < 10ms
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6, 15.7, 15.8_
  
  - [ ] 23.2 Validate cache performance
    - Verify cache hit rate > 50% for repeated prompts
    - Test system with 100 concurrent requests
    - _Requirements: 15.9, 15.10_

- [ ] 24. Final Integration and Deployment Preparation
  - [ ] 24.1 Run complete system test
    - Test all features end-to-end
    - Test with various agent scenarios
    - Test error scenarios and recovery
    - Verify all metrics are tracked correctly
    - _Requirements: 14.1-14.10_
  
  - [ ] 24.2 Create deployment checklist
    - Document database migration steps
    - Document Ollama model installation (nomic-embed-text)
    - Document environment variable configuration
    - Document monitoring setup
    - _Requirements: 18.1_
  
  - [ ] 24.3 Final checkpoint
    - Verify all requirements are met
    - Verify all tests pass
    - Verify documentation is complete
    - Ask the user for final review

## Notes

- Tasks marked with `*` are optional testing tasks and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- All new components integrate seamlessly with existing 15-step pipeline
- Zero breaking changes to existing v4.0 functionality
- System maintains 100% offline capability with Ollama
