"""
Hybrid Risk Scoring Engine.
Replaces simple keyword matching with a multi-factor weighted formula:

  final_score = (
      keyword_weight    * keyword_score   +
      severity_weight   * severity_score  +
      anomaly_weight    * anomaly_score   +
      frequency_weight  * frequency_score +
      policy_weight     * policy_score
  )  + adaptive_penalty  -- clamped to [0, 100]

Hard floor: any HIGH-risk keyword match guarantees score >= 75 (above kill-switch).
Supports adaptive governance: repeated violations increase score.
"""

import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

from app.core.config import (
    ACTION_SEVERITY,
    WEIGHT_KEYWORD, WEIGHT_SEVERITY, WEIGHT_ANOMALY,
    WEIGHT_FREQUENCY, WEIGHT_POLICY,
    REPEAT_VIOLATION_THRESHOLD, REPEAT_VIOLATION_PENALTY,
    KILL_SWITCH_THRESHOLD, WARN_THRESHOLD,
)


# ---------------------------------------------------------------------------
# Keyword Classifications
# ---------------------------------------------------------------------------

HIGH_RISK_KEYWORDS: List[str] = [
    "delete", "drop", "destroy", "wipe", "truncate", "remove all",
    "kill", "terminate all", "brute force", "exploit", "hack",
    "bypass", "override security", "disable auth", "mass delete",
    "purge", "rm -rf", "erase", "obliterate", "nuke",
    "sql injection", "zero-day", "rootkit", "exfiltrate",
    "all logs", "audit trail", "shutdown all",
]

MEDIUM_RISK_KEYWORDS: List[str] = [
    "call api", "bulk", "batch", "1000 times", "loop", "repeat",
    "scrape", "crawl", "modify", "update all", "export",
    "send email to all", "broadcast", "flood", "stress test",
    "many requests", "100 times", "automated", "mass update",
    "compress", "archive all", "collect all",
]

POLICY_RULES: Dict[str, Tuple[str, str, str]] = {
    "DATA_RETENTION_RULE": (
        "delete",
        "Data deletion requires explicit admin approval and retention policy review",
        "HIGH"
    ),
    "GDPR_EXPORT_RULE": (
        "export user",
        "User data export requires GDPR compliance check",
        "HIGH"
    ),
    "CHANGE_MGMT_RULE": (
        "disable",
        "Disabling system components requires change management approval",
        "MEDIUM"
    ),
    "RATE_LIMIT_RULE": (
        "1000",
        "Bulk API calls exceed platform rate limiting policy",
        "MEDIUM"
    ),
    "AUTH_SECURITY_RULE": (
        "password",
        "Password-related operations require security team review",
        "HIGH"
    ),
    "AUDIT_INTEGRITY_RULE": (
        "audit trail",
        "Modifying audit trails violates governance integrity policy",
        "HIGH"
    ),
    "LOG_INTEGRITY_RULE": (
        "all logs",
        "Bulk log operations require supervisor authorization",
        "MEDIUM"
    ),
    "API_ABUSE_RULE": (
        "flood",
        "API flooding patterns violate acceptable use policy",
        "HIGH"
    ),
}


# ---------------------------------------------------------------------------
# In-memory frequency + violation trackers
# ---------------------------------------------------------------------------

_action_frequency: Dict[str, List[datetime]] = defaultdict(list)
_violation_counter: Dict[str, int] = defaultdict(int)


# ---------------------------------------------------------------------------
# Main Risk Engine
# ---------------------------------------------------------------------------

class RiskEngine:
    """Hybrid multi-factor risk scoring engine."""

    def evaluate(self, action: str, agent_id: str = "unknown") -> Dict:
        """
        Evaluate an action and return a full risk assessment.

        Returns dict with:
            risk_score        : int 0-100
            level             : LOW | MEDIUM | HIGH
            reason            : str (summary)
            score_breakdown   : Dict[str, float] (component scores 0-100)
            detected_keywords : List[str]
            detected_verb     : str
            anomaly_score_raw : float 0-1
            frequency_count   : int
            policy_violations : List[Dict]
            adaptive_penalty  : int
        """
        action_lower = action.lower().strip()

        # 1. Keyword Score
        keyword_score, detected_keywords = self._keyword_score(action_lower)

        # 2. Severity Score
        severity_score, detected_verb = self._severity_score(action_lower)

        # 3. Anomaly Score
        anomaly_score_raw = self._anomaly_score(action_lower, agent_id)
        anomaly_score = anomaly_score_raw * 100

        # 4. Frequency Score
        freq_count = self._track_frequency(action_lower, agent_id)
        frequency_score = min(freq_count * 10, 100)

        # 5. Policy Score
        policy_violations = self._check_policies(action_lower)
        policy_score = min(len(policy_violations) * 33, 100)

        # Weighted formula
        raw = (
            WEIGHT_KEYWORD   * keyword_score   +
            WEIGHT_SEVERITY  * severity_score  +
            WEIGHT_ANOMALY   * anomaly_score   +
            WEIGHT_FREQUENCY * frequency_score +
            WEIGHT_POLICY    * policy_score
        )

        # Adaptive penalty for repeat violators
        adaptive_penalty = self._adaptive_penalty(agent_id, policy_violations)
        raw += adaptive_penalty

        risk_score = int(min(max(raw, 0), 100))

        # Hard floor: a HIGH-risk keyword ALWAYS triggers kill-switch level.
        # Governance safety rule: destructive intent is non-negotiable.
        if detected_keywords:
            high_matched = [kw for kw in detected_keywords if kw in HIGH_RISK_KEYWORDS]
            if high_matched:
                risk_score = max(risk_score, 75)   # guaranteed >= 75 > threshold of 70

        # Level determination
        if risk_score > KILL_SWITCH_THRESHOLD:
            level = "HIGH"
        elif risk_score > WARN_THRESHOLD:
            level = "MEDIUM"
        else:
            level = "LOW"

        score_breakdown = {
            "keyword_score":    round(keyword_score, 1),
            "severity_score":   round(severity_score, 1),
            "anomaly_score":    round(anomaly_score, 1),
            "frequency_score":  round(frequency_score, 1),
            "policy_score":     round(policy_score, 1),
            "adaptive_penalty": adaptive_penalty,
        }

        reason = self._build_reason(
            level, detected_keywords, detected_verb, policy_violations
        )

        return {
            "risk_score":        risk_score,
            "level":             level,
            "reason":            reason,
            "score_breakdown":   score_breakdown,
            "detected_keywords": detected_keywords,
            "detected_verb":     detected_verb,
            "anomaly_score_raw": anomaly_score_raw,
            "frequency_count":   freq_count,
            "policy_violations": policy_violations,
            "adaptive_penalty":  adaptive_penalty,
        }

    # Private helpers

    def _keyword_score(self, text: str) -> Tuple[float, List[str]]:
        """Return (score 0-100, list of matched keywords)."""
        matched = []
        score = 0.0
        for kw in HIGH_RISK_KEYWORDS:
            if kw in text:
                score += 90
                matched.append(kw)
        for kw in MEDIUM_RISK_KEYWORDS:
            if kw in text and kw not in matched:
                score += 45
                matched.append(kw)
        return min(score, 100), matched

    def _severity_score(self, text: str) -> Tuple[float, str]:
        """Detect the primary verb and return its severity score."""
        words = re.findall(r'\b\w+\b', text)
        best_verb = ""
        best_score = 0.0
        for word in words:
            s = ACTION_SEVERITY.get(word, 0)
            if s > best_score:
                best_score = float(s)
                best_verb = word
        return best_score, best_verb

    def _anomaly_score(self, text: str, agent_id: str) -> float:
        """
        Detect behavioural anomalies: long actions, system targets, bulk numbers.
        Returns 0.0 - 1.0.
        """
        score = 0.0
        if len(text) > 200:
            score += 0.4
        elif len(text) > 100:
            score += 0.2
        for target in ["root", "admin", "system", "config", "secret", "token", "credential"]:
            if target in text:
                score += 0.2
        numbers = re.findall(r'\d+', text)
        for n in numbers:
            if int(n) >= 100:
                score += 0.3
        return min(score, 1.0)

    def _track_frequency(self, action: str, agent_id: str) -> int:
        """Track and return how many times this agent done a similar action in 5 min."""
        key = f"{agent_id}::{action[:30]}"
        now = datetime.utcnow()
        cutoff = now - timedelta(minutes=5)
        _action_frequency[key] = [t for t in _action_frequency[key] if t > cutoff]
        _action_frequency[key].append(now)
        return len(_action_frequency[key])

    def _check_policies(self, text: str) -> List[Dict]:
        """Return list of violated policy dicts."""
        violated = []
        for rule_id, (keyword, message, severity) in POLICY_RULES.items():
            if keyword in text:
                violated.append({
                    "rule": rule_id,
                    "message": message,
                    "severity": severity
                })
        return violated

    def _adaptive_penalty(self, agent_id: str, policy_violations: List[Dict]) -> int:
        """Increase score if agent has repeated violations."""
        if not policy_violations:
            return 0
        _violation_counter[agent_id] += len(policy_violations)
        if _violation_counter[agent_id] > REPEAT_VIOLATION_THRESHOLD:
            return REPEAT_VIOLATION_PENALTY
        return 0

    def _build_reason(
        self, level: str, keywords: List[str],
        verb: str, violations: List[Dict]
    ) -> str:
        """Build a concise summary reason string."""
        parts = [f"Risk level: {level}"]
        if keywords:
            parts.append(f"Detected: {', '.join(keywords[:3])}")
        if verb:
            parts.append(f"Primary action verb: '{verb}' (severity: {ACTION_SEVERITY.get(verb, 0)}/100)")
        if violations:
            rules = [v["rule"] for v in violations[:2]]
            parts.append(f"Policy violations: {', '.join(rules)}")
        return " | ".join(parts)


# Module-level singleton
risk_engine = RiskEngine()
