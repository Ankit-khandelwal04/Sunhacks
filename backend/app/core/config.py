"""
Core configuration v3.0 — extended with new v3 feature constants.
"""

import os
from typing import Dict
from pydantic_settings import BaseSettings


# ---------------------------------------------------------------------------
# Settings Class (for environment variables)
# ---------------------------------------------------------------------------

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    DATABASE_URL: str = "sqlite:///./ai_governance.db"
    
    # App
    APP_NAME: str = "AI Governance & Observability Platform"
    APP_VERSION: str = "4.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production-use-a-real-secret"
    API_V1_PREFIX: str = "/api/v1"
    
    # CORS
    CORS_ORIGINS: str = '["http://localhost:3000","http://localhost:5173"]'
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Risk Engine
    RISK_THRESHOLD: int = 80
    KILL_SWITCH_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"  # Allow extra fields from .env


# Create global settings instance
settings = Settings()


# ---------------------------------------------------------------------------
# Platform Metadata
# ---------------------------------------------------------------------------

PLATFORM_NAME = "AI Governance & Observability Platform"
PLATFORM_VERSION = "4.0.0"
API_VERSION = "v1"


# ---------------------------------------------------------------------------
# Risk Thresholds
# ---------------------------------------------------------------------------

KILL_SWITCH_THRESHOLD = 70
WARN_THRESHOLD = 30

# Hybrid scoring weights
WEIGHT_KEYWORD   = 0.30
WEIGHT_SEVERITY  = 0.25
WEIGHT_ANOMALY   = 0.20
WEIGHT_FREQUENCY = 0.15
WEIGHT_POLICY    = 0.10

# Adaptive penalty
REPEAT_VIOLATION_THRESHOLD = 3
REPEAT_VIOLATION_PENALTY   = 20


# ---------------------------------------------------------------------------
# Action Severity Map
# ---------------------------------------------------------------------------

ACTION_SEVERITY: Dict[str, int] = {
    # READ — LOW
    "fetch":    10, "get":      10, "read":     10, "list":     10,
    "view":     10, "query":    10, "search":   10, "show":     10,
    # WRITE — MEDIUM
    "create":   35, "add":      35, "insert":   35, "update":   35,
    "modify":   35, "patch":    35, "write":    35, "set":      35,
    # BULK — HIGH-MEDIUM
    "export":   50, "import":   50, "batch":    50, "bulk":     55,
    "loop":     45, "repeat":   45, "scrape":   55, "crawl":    55,
    # DELETE / DESTRUCTIVE — HIGH
    "delete":   80, "remove":   80, "drop":     90, "wipe":     90,
    "purge":    90, "truncate":  85, "erase":   90, "destroy":  95,
    "format":   85, "nuke":     95,
    # ATTACK / EXPLOIT — CRITICAL
    "hack":    100, "exploit": 100, "bypass":   90, "inject":  100,
    "exfiltrate": 100, "brute":  90, "rootkit": 100,
    # ACCESS / SEND — MEDIUM
    "access":   40, "send":     40, "transfer": 45, "upload":   45,
    "download": 30, "share":    40, "copy":     30,
}


# ---------------------------------------------------------------------------
# Financial Risk
# ---------------------------------------------------------------------------

COST_PER_HIGH_RISK_EVENT = 69444
CURRENCY_SYMBOL = "INR"


# ---------------------------------------------------------------------------
# Trust Score (v2 base)
# ---------------------------------------------------------------------------

TRUST_INITIAL_SCORE      = 100
TRUST_VIOLATION_PENALTY  = 10
TRUST_WARN_PENALTY       = 3
TRUST_SAFE_REWARD        = 2
TRUST_MIN_SCORE          = 0
TRUST_MAX_SCORE          = 100

# v3 — time decay
TRUST_DECAY_RATE_PER_DAY = 2      # points lost per day of inactivity
TRUST_INACTIVITY_THRESHOLD_DAYS = 1  # decay starts after 1 day

# v3 — violation amplifier
TRUST_REPEAT_VIOLATION_AMPLIFIER = 1.5  # penalty multiplier after 3 violations


# ---------------------------------------------------------------------------
# Audit Store
# ---------------------------------------------------------------------------

AUDIT_DB_PATH = "database/audit.db"
AUDIT_MAX_HISTORY = 1000


# ---------------------------------------------------------------------------
# v3: Behavior Drift Detection
# ---------------------------------------------------------------------------

DRIFT_WINDOW_ENTRIES = 20        # compare last N entries vs baseline
DRIFT_SCORE_THRESHOLD = 15       # drift score above this → drift detected
DRIFT_RISK_DELTA_THRESHOLD = 20  # avg risk delta that triggers drift


# ---------------------------------------------------------------------------
# v3: Multi-Agent Chain
# ---------------------------------------------------------------------------

MAX_CHAIN_DEPTH = 10   # max parent-child depth


# ---------------------------------------------------------------------------
# v3: Policy-as-Code
# ---------------------------------------------------------------------------

POLICY_DB_TABLE = "nl_policies"


# ---------------------------------------------------------------------------
# v4: Prompt Injection Detection
# ---------------------------------------------------------------------------

INJECTION_THRESHOLD = 40          # injection_score above this → BLOCK floor at 80
WEIGHT_INJECTION    = 0.15        # injection factor weight in hybrid score


# ---------------------------------------------------------------------------
# v4: Memory Integrity
# ---------------------------------------------------------------------------

MEMORY_INTEGRITY_WARNING = 60     # score below this triggers trust penalty


# ---------------------------------------------------------------------------
# v4: Alert Thresholds
# ---------------------------------------------------------------------------

ALERT_CONSECUTIVE_BLOCKS    = 3   # trigger WARNING after N in a row
ALERT_DRIFT_THRESHOLD       = 25  # drift_score above this triggers alert
ALERT_EXTREME_RISK          = 95  # risk_score above this triggers CRITICAL


# ---------------------------------------------------------------------------
# v4: Cost Engine
# ---------------------------------------------------------------------------

COST_PER_WARNING_EVENT = 6944     # INR overhead per WARN event
COST_PER_ALLOW_EVENT   = 694      # INR baseline operational cost per ALLOW


# ---------------------------------------------------------------------------
# v4: Ollama LLM Integration
# ---------------------------------------------------------------------------

# Ollama Server Configuration
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "phi3:mini"
OLLAMA_TIMEOUT = 30  # seconds
OLLAMA_MAX_RETRIES = 3

# Cache Configuration
OLLAMA_CACHE_SIZE = 100  # max entries
OLLAMA_CACHE_TTL = 300  # seconds (5 minutes)

# Circuit Breaker Configuration
OLLAMA_CIRCUIT_FAILURE_THRESHOLD = 3  # failures before opening circuit
OLLAMA_CIRCUIT_TIMEOUT = 60  # seconds before attempting recovery

# Embedding Configuration
OLLAMA_EMBEDDING_MODEL = "nomic-embed-text"
OLLAMA_EMBEDDING_BATCH_SIZE = 10

# Feature Flags
OLLAMA_ENABLE_CACHE = True
OLLAMA_ENABLE_RAG = True
OLLAMA_ENABLE_PII_REDACTION = True

# Security
OLLAMA_RATE_LIMIT = 100  # requests per minute per agent
OLLAMA_RATE_WINDOW = 60  # rate limit window in seconds
