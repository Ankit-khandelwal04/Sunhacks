# Implementation Plan: Ollama LLM Integration

## Overview

This plan migrates the AI Governance & Observability Platform from OpenAI's GPT-3.5-turbo to local LLMs using Ollama. The implementation preserves all v4.0 governance features while eliminating external API dependencies through a new OllamaService with circuit breaker, retry logic, caching, and comprehensive fallback mechanisms.

## Tasks

- [x] 1. Create core Ollama service infrastructure
  - [x] 1.1 Implement OllamaService class with circuit breaker pattern
    - Create `backend/app/services/ollama_service.py`
    - Implement CircuitBreaker class with CLOSED/OPEN/HALF_OPEN states
    - Implement state transitions: 3 failures → OPEN, 60s timeout → HALF_OPEN, success → CLOSED
    - Add circuit breaker statistics tracking (total_calls, success_count, failure_count)
    - _Requirements: 2.5, 9.1, 9.2, 9.3, 9.4, 9.5_
  
  - [x] 1.2 Add retry logic with exponential backoff
    - Implement call_with_retry function with 3 max retries
    - Use exponential backoff delays: 1s, 2s, 4s
    - Handle ConnectionError and TimeoutError exceptions
    - Log retry attempts with attempt number and delay
    - _Requirements: 2.1_
  
  - [x] 1.3 Implement LRU cache with TTL expiration
    - Create LLMCache class with max_size=100, ttl=300s
    - Implement get/set methods with SHA256 prompt hashing
    - Add LRU eviction when cache is full
    - Track cache statistics (hits, misses, evictions)
    - _Requirements: 8.1, 8.5_
  
  - [x] 1.4 Add Ollama API integration methods
    - Implement call_llm method with timeout (30s default)
    - Add is_available method to check Ollama connectivity
    - Implement get_circuit_state and get_stats methods
    - Add reset_circuit method for manual recovery
    - Support configuration from environment variables (OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT)
    - _Requirements: 1.1, 1.2, 1.4, 2.2, 2.3_
  
  - [ ]* 1.5 Write property test for circuit breaker state machine
    - **Property 3: Circuit Breaker State Machine**
    - **Validates: Requirements 2.5, 9.1, 9.2, 9.3, 9.4, 9.5**
    - Test state transitions with sequences of success/failure calls
    - Verify CLOSED → OPEN after 3 failures, OPEN → HALF_OPEN after 60s, HALF_OPEN → CLOSED on success
  
  - [ ]* 1.6 Write property test for LRU cache with TTL
    - **Property 4: LRU Cache with TTL**
    - **Validates: Requirements 8.1, 8.5**
    - Test cache returns same result for duplicate prompts within TTL
    - Verify LRU eviction when cache reaches max_size

- [ ] 2. Create database schema for LLM logging
  - [ ] 2.1 Create llm_logs table migration
    - Add table with columns: id, timestamp, agent_id, model, prompt_length, response_time_ms, success, error_type, error_message, retry_count, cache_hit, fallback_triggered, circuit_breaker_state, tokens_used, decision, risk_score, session_id, chain_id
    - Create indexes on timestamp, agent_id, and success columns
    - _Requirements: 11.1, 11.2, 11.5_
  
  - [ ] 2.2 Implement LLM logging in OllamaService
    - Add log_llm_call method to write to llm_logs table
    - Log all calls (success and failure) with complete metadata
    - Include circuit breaker state and cache hit status in logs
    - _Requirements: 2.4, 11.1, 11.2, 11.5_

- [ ] 3. Implement embedding service for RAG
  - [ ] 3.1 Create EmbeddingService class
    - Create `backend/app/services/embedding_service.py`
    - Implement embed_text method using nomic-embed-text model
    - Add embed_batch method for efficient batch processing
    - Implement compute_similarity for cosine similarity calculation
    - Support configuration from OLLAMA_EMBEDDING_MODEL environment variable
    - _Requirements: 13.1, 13.2, 13.4, 13.5_
  
  - [ ] 3.2 Create policy_embeddings table
    - Add table with columns: policy_id, embedding (BLOB), embedding_model, created_at
    - Create index on created_at column
    - Add foreign key constraint to nl_policies table
    - _Requirements: 14.1, 14.2_
  
  - [ ] 3.3 Implement find_similar_policies method
    - Generate embedding for query text
    - Compute cosine similarity with all policy embeddings
    - Return top-k most similar policies with scores
    - _Requirements: 14.3, 14.4, 14.5_
  
  - [ ]* 3.4 Write property test for embedding generation
    - **Property 11: Embedding Generation and Caching**
    - **Validates: Requirements 13.1, 13.2, 13.4, 13.5**
    - Test embeddings are 768-dimensional vectors
    - Verify caching with document hash as key
    - Test batch embedding efficiency

- [ ] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Update main agent to use Ollama
  - [x] 5.1 Replace ChatOpenAI with Ollama LLM
    - Modify `backend/app/agents/main_agent.py`
    - Replace `from langchain_openai import ChatOpenAI` with `from langchain_community.llms import Ollama`
    - Update _get_llm function to return Ollama instance
    - Use ollama_service.is_available() to check availability
    - Configure with OLLAMA_BASE_URL, OLLAMA_MODEL, temperature=0, num_predict=512
    - _Requirements: 1.1, 1.2, 1.3_
  
  - [ ] 5.2 Integrate OllamaService with agent execution
    - Import ollama_service singleton
    - Wrap LLM calls with circuit breaker and cache
    - Handle fallback to local mode on Ollama failure
    - Preserve existing run_governance_agent interface
    - _Requirements: 2.2, 3.4, 6.3, 7.5_
  
  - [ ]* 5.3 Write property test for fallback activation
    - **Property 1: Fallback Activation on Ollama Failure**
    - **Validates: Requirements 1.3, 2.2, 2.3, 3.4, 6.3, 7.5**
    - Test system activates local mode on: unavailable, timeout, parse error, invalid output, exhausted retries
    - Verify system continues processing without crashing

- [x] 6. Enhance prompt templates for Ollama
  - [x] 6.1 Update system prompt with JSON formatting instructions
    - Modify `backend/app/agents/prompts.py`
    - Add explicit JSON schema example to GOVERNANCE_SYSTEM_PROMPT
    - Include "You must respond with valid JSON" directive
    - Specify output format with all required fields
    - _Requirements: 5.1, 5.2, 5.3_
  
  - [ ] 6.2 Create build_governance_prompt function
    - Add structured prompt template with CONTEXT, ACTION, TASK sections
    - Include risk indicators and policy violation guidance
    - Format for Ollama's instruction-following style
    - _Requirements: 5.1, 5.2_
  
  - [ ]* 6.3 Write property test for structured prompt template
    - **Property 9: Structured Prompt Template**
    - **Validates: Requirements 5.1, 5.2, 5.3**
    - Test prompt contains: system instructions, context, action, JSON schema, formatting directive
    - Verify all required sections present for any action input

- [ ] 7. Implement JSON output parser with fallback strategies
  - [ ] 7.1 Create parse_agent_output with multiple strategies
    - Modify `backend/app/agents/workflows.py`
    - Implement Strategy 1: Direct JSON parse
    - Implement Strategy 2: Extract from markdown code blocks (```json...```)
    - Implement Strategy 3: Regex extraction of JSON objects
    - Implement Strategy 4: Fallback to local mode
    - Log warnings when fallback strategies are used
    - _Requirements: 6.1, 6.2, 6.4_
  
  - [ ] 7.2 Implement validate_llm_output with safety overrides
    - Validate decision ∈ {ALLOW, WARN, BLOCK}
    - Clamp risk_score to [0, 100]
    - Apply safety override: risk_score > 70 → BLOCK with kill_switch
    - Apply safety override: risk_score ≤ 30 with BLOCK → ALLOW
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 6.5_
  
  - [ ]* 7.3 Write property test for output validation
    - **Property 6: Output Validation and Safety Overrides**
    - **Validates: Requirements 7.1, 7.2, 7.3, 7.4, 6.5**
    - Test validation with invalid decisions, out-of-range risk scores
    - Verify safety overrides: risk > 70 → BLOCK, risk ≤ 30 + BLOCK → ALLOW
  
  - [ ]* 7.4 Write property test for JSON parsing fallback
    - **Property 7: JSON Parsing with Multiple Fallback Strategies**
    - **Validates: Requirements 6.1, 6.2, 6.4**
    - Test parser attempts all strategies: direct, markdown, regex, fallback
    - Verify fallback only triggered when all strategies fail

- [ ] 8. Integrate RAG-based policy retrieval
  - [ ] 8.1 Update policy_parser to generate embeddings
    - Modify `backend/app/utils/nlp_policy_mapper.py` or create new module
    - When add_policy is called, generate embedding using EmbeddingService
    - Store embedding in policy_embeddings table
    - _Requirements: 14.1, 14.2_
  
  - [ ] 8.2 Add RAG support to prompt building
    - Modify build_governance_prompt to accept enable_rag parameter
    - When enabled, call embedding_service.find_similar_policies(action, top_k=3)
    - Inject top-3 policies into prompt context section
    - _Requirements: 14.3, 14.4, 14.5_
  
  - [ ]* 8.3 Write property test for RAG policy retrieval
    - **Property 13: RAG-Based Policy Retrieval**
    - **Validates: Requirements 14.1, 14.2, 14.3, 14.4, 14.5**
    - Test RAG enabled: generates embeddings, retrieves top-3, injects into prompt
    - Test RAG disabled: skips all RAG steps

- [ ] 9. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Add security features
  - [ ] 10.1 Implement PII redaction
    - Create `backend/app/utils/pii_redactor.py`
    - Detect and redact emails, phone numbers, SSNs with [REDACTED] placeholders
    - Apply redaction to all prompts before sending to Ollama
    - _Requirements: 19.1, 19.3_
  
  - [ ] 10.2 Implement rate limiting per agent
    - Add rate limiter to OllamaService (100 requests per minute per agent_id)
    - Track request counts with sliding window
    - Return error response when limit exceeded
    - _Requirements: 19.2_
  
  - [ ]* 10.3 Write property test for PII redaction
    - **Property 14: PII Redaction and Input Sanitization**
    - **Validates: Requirements 19.1, 19.3**
    - Test detection and redaction of emails, phones, SSNs
    - Verify [REDACTED] placeholders replace PII
  
  - [ ]* 10.4 Write property test for rate limiting
    - **Property 15: Rate Limiting per Agent**
    - **Validates: Requirements 19.2**
    - Test requests exceeding 100/min are rejected
    - Verify error response returned

- [ ] 11. Update agent service integration
  - [ ] 11.1 Ensure agent_service handles Ollama mode
    - Verify `backend/app/services/agent_service.py` handles mode="llm_agent" and mode="local_fallback"
    - Ensure Step 4 (Core Agent) properly catches Ollama exceptions
    - Verify fallback to full_local_evaluation when LLM fails
    - No changes needed if already handling both modes
    - _Requirements: 1.3, 2.2, 3.4_
  
  - [ ]* 11.2 Write property test for v4.0 feature preservation
    - **Property 12: v4.0 Governance Feature Preservation**
    - **Validates: Requirements 17.1, 17.2, 17.3**
    - Test all 15 governance pipeline steps execute with Ollama
    - Verify IAM, injection detection, memory integrity, risk scoring, policy enforcement, drift detection, prediction, sandbox, compliance, trust, cost, alerts, audit all work identically

- [x] 12. Add configuration and environment variables
  - [x] 12.1 Update config.py with Ollama settings
    - Add to `backend/app/core/config.py`
    - Add OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT, OLLAMA_MAX_RETRIES
    - Add OLLAMA_CACHE_SIZE, OLLAMA_CACHE_TTL
    - Add OLLAMA_CIRCUIT_FAILURE_THRESHOLD, OLLAMA_CIRCUIT_TIMEOUT
    - Add OLLAMA_EMBEDDING_MODEL, OLLAMA_EMBEDDING_BATCH_SIZE
    - Add OLLAMA_ENABLE_CACHE, OLLAMA_ENABLE_RAG, OLLAMA_RATE_LIMIT, OLLAMA_ENABLE_PII_REDACTION
    - _Requirements: 1.4, 4.3, 12.2_
  
  - [x] 12.2 Update .env.example with Ollama variables
    - Add all Ollama configuration variables with default values
    - Include comments explaining each variable
    - _Requirements: 1.4, 12.2_
  
  - [ ]* 12.3 Write property test for configuration from environment
    - **Property 2: Configuration from Environment Variables**
    - **Validates: Requirements 1.4, 4.3, 12.2**
    - Test each Ollama config parameter uses environment variable when set
    - Verify defaults used when environment variables not set

- [ ] 13. Add API endpoints for LLM observability
  - [ ] 13.1 Create /api/v1/llm/logs endpoint
    - Add route to `backend/app/api/routes/` (create new file or add to existing)
    - Query llm_logs table with filters (agent_id, timestamp range, success)
    - Return paginated results with statistics
    - _Requirements: 11.3, 11.4_
  
  - [ ] 13.2 Create /api/v1/llm/models endpoint
    - List available Ollama models
    - Show current model configuration
    - Include model metadata (size, quantization)
    - _Requirements: 4.1, 4.2_
  
  - [ ] 13.3 Update health endpoint with Ollama status
    - Modify existing health check endpoint
    - Add ollama_available, ollama_model, circuit_breaker_state fields
    - Include cache statistics (hit_rate, size)
    - _Requirements: 3.1, 3.2, 3.3_
  
  - [ ] 13.4 Create /api/v1/llm/circuit/reset endpoint
    - Add admin endpoint to manually reset circuit breaker
    - Require authentication/authorization
    - Log reset action to audit trail
    - _Requirements: 9.5_

- [ ] 14. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 15. Remove OpenAI dependencies
  - [ ] 15.1 Remove OpenAI imports from codebase
    - Remove `from langchain_openai import ChatOpenAI` from main_agent.py
    - Search for any other OpenAI imports in codebase
    - Remove OPENAI_API_KEY from .env.example
    - _Requirements: 1.1, 16.1_
  
  - [ ] 15.2 Update requirements.txt
    - Remove openai and langchain-openai packages
    - Add langchain-community package
    - Verify no OpenAI dependencies remain
    - _Requirements: 16.1, 16.2_
  
  - [ ] 15.3 Update documentation
    - Update README.md with Ollama installation instructions
    - Document environment variables in README
    - Add troubleshooting section for common Ollama issues
    - _Requirements: 1.4, 12.1, 12.2_

- [ ] 16. Write integration tests
  - [ ]* 16.1 Write integration test for Ollama connection
    - Test Ollama availability check
    - Test model loading and initialization
    - Test prompt execution and response parsing
    - _Requirements: 1.1, 1.2, 3.1_
  
  - [ ]* 16.2 Write integration test for fallback activation
    - Test fallback when Ollama unavailable
    - Test fallback on timeout
    - Test fallback on parse error
    - _Requirements: 1.3, 2.2, 3.4_
  
  - [ ]* 16.3 Write integration test for cache effectiveness
    - Test cache hit on duplicate prompts
    - Test TTL expiration
    - Test LRU eviction
    - _Requirements: 8.1, 8.5_
  
  - [ ]* 16.4 Write integration test for governance pipeline
    - Test all 15 steps execute with Ollama
    - Test IAM, injection detection, memory integrity preserved
    - Test audit logging completeness
    - _Requirements: 17.1, 17.2, 17.3_

- [ ] 17. Final checkpoint and validation
  - [ ] 17.1 Run all tests and verify coverage
    - Run pytest with coverage report
    - Verify >90% coverage for new modules
    - Ensure all property tests pass 100 iterations
    - _Requirements: All_
  
  - [ ] 17.2 Verify zero OpenAI API calls
    - Search codebase for openai imports
    - Verify no OpenAI API keys in configuration
    - Test system works without OPENAI_API_KEY
    - _Requirements: 16.1, 16.2_
  
  - [ ] 17.3 Performance validation
    - Measure p95 response time (<2s target)
    - Measure cache hit rate (>50% target)
    - Measure circuit breaker recovery time (<60s target)
    - _Requirements: 8.2, 8.3, 8.4, 9.4_

## Notes

- Tasks marked with `*` are optional testing tasks and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation at key milestones
- Property tests validate universal correctness properties across all inputs
- Unit tests validate specific examples and edge cases
- All 15 governance pipeline steps must work identically with Ollama as with OpenAI
- The implementation uses Python with LangChain, Hypothesis for property testing, and pytest for unit testing
