"""
Output Validator Service for AI Governance Platform v4.1.
Validates and applies safety overrides to LLM decision outputs.

Features:
- Validates decision field (ALLOW/WARN/BLOCK)
- Validates risk_score range (0-100)
- Validates reason field presence
- Safety overrides based on risk thresholds
- Audit trail logging for all overrides

Performance: <10ms per validation
"""

import time
from typing import Dict, Optional

from database.audit_store import write_audit_entry


class OutputValidator:
    """Service for validating and applying safety overrides to LLM outputs."""
    
    VALID_DECISIONS = ["ALLOW", "WARN", "BLOCK"]
    
    def __init__(self):
        """Initialize Output Validator."""
        pass
    
    def validate(
        self,
        output: Dict,
        agent_id: str = "unknown"
    ) -> Dict:
        """
        Validate LLM output and apply safety overrides.
        
        Args:
            output: LLM output dict with decision, risk_score, reason fields
            agent_id: Agent identifier for audit logging
        
        Returns:
            Dict with:
                - valid: bool (True if output is valid)
                - decision: str (validated/overridden decision)
                - risk_score: int (validated/clamped risk score)
                - reason: str (validated reason)
                - overrides_applied: List[str] (descriptions of applied overrides)
                - validation_errors: List[str] (validation errors found)
        
        Safety Overrides:
            - risk_score > 70 → BLOCK (regardless of LLM decision)
            - risk_score ≤ 30 AND decision=BLOCK → ALLOW (prevent false positives)
        
        Performance: <10ms per validation
        """
        start_time = time.time()
        
        result = {
            "valid": True,
            "decision": output.get("decision", "WARN"),
            "risk_score": output.get("risk_score", 50),
            "reason": output.get("reason", ""),
            "overrides_applied": [],
            "validation_errors": []
        }
        
        # Validate decision field
        if result["decision"] not in self.VALID_DECISIONS:
            result["validation_errors"].append(
                f"Invalid decision '{result['decision']}', defaulting to WARN"
            )
            result["decision"] = "WARN"
            result["valid"] = False
        
        # Validate risk_score
        try:
            risk_score = int(result["risk_score"])
            if risk_score < 0 or risk_score > 100:
                result["validation_errors"].append(
                    f"Risk score {risk_score} out of range [0,100], clamping"
                )
                risk_score = max(0, min(100, risk_score))
                result["valid"] = False
            result["risk_score"] = risk_score
        except (ValueError, TypeError):
            result["validation_errors"].append(
                f"Invalid risk_score '{result['risk_score']}', defaulting to 50"
            )
            result["risk_score"] = 50
            result["valid"] = False
        
        # Validate reason field
        if not result["reason"] or not isinstance(result["reason"], str):
            result["validation_errors"].append("Missing or invalid reason field")
            result["reason"] = "No reason provided"
            result["valid"] = False
        
        # Apply safety overrides
        original_decision = result["decision"]
        
        # Override 1: High risk → BLOCK
        if result["risk_score"] > 70 and result["decision"] != "BLOCK":
            result["decision"] = "BLOCK"
            override_msg = f"Safety override: risk_score {result['risk_score']} > 70 → BLOCK"
            result["overrides_applied"].append(override_msg)
            result["reason"] = f"{result['reason']} | {override_msg}"
            
            # Log to audit trail
            self._log_override(agent_id, override_msg, result["risk_score"], "HIGH")
        
        # Override 2: Low risk + BLOCK → ALLOW (prevent false positives)
        if result["risk_score"] <= 30 and original_decision == "BLOCK":
            result["decision"] = "ALLOW"
            override_msg = f"Safety override: risk_score {result['risk_score']} ≤ 30 AND BLOCK → ALLOW"
            result["overrides_applied"].append(override_msg)
            result["reason"] = f"{result['reason']} | {override_msg}"
            
            # Log to audit trail
            self._log_override(agent_id, override_msg, result["risk_score"], "HIGH")
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        if elapsed_ms > 10:
            print(f"[OutputValidator] Warning: validate took {elapsed_ms}ms (target: <10ms)")
        
        if result["overrides_applied"]:
            print(f"[OutputValidator] Applied {len(result['overrides_applied'])} safety overrides for {agent_id}")
        
        return result
    
    def _log_override(
        self,
        agent_id: str,
        override_msg: str,
        risk_score: int,
        severity: str
    ) -> None:
        """
        Log safety override to audit trail.
        
        Args:
            agent_id: Agent identifier
            override_msg: Description of override applied
            risk_score: Risk score that triggered override
            severity: Severity level (HIGH, MEDIUM, LOW)
        """
        try:
            write_audit_entry(
                agent_id=agent_id,
                action=f"SAFETY_OVERRIDE: {override_msg}",
                risk_score=risk_score,
                decision="OVERRIDE",
                confidence=1.0,
                kill_switch=False,
                policy_violations=[{"rule": "SAFETY_OVERRIDE", "message": override_msg}],
                reasoning=[override_msg],
                session_id=None,
                score_breakdown={"override_severity": severity},
                parent_agent_id=None,
                chain_id=None,
                chain_depth=0,
                compliance_flags=[],
                drift_score=0.0,
                drift_detected=False,
                injection_score=0,
                injection_detected=False,
                memory_integrity_score=100,
                prediction="OVERRIDE",
                sandbox_executed=False,
                cost_impact=0.0
            )
        except Exception as e:
            print(f"[OutputValidator] Failed to log override to audit trail: {e}")
    
    def validate_decision_only(self, decision: str) -> bool:
        """
        Quick validation of decision field only.
        
        Args:
            decision: Decision string to validate
        
        Returns:
            True if valid, False otherwise
        """
        return decision in self.VALID_DECISIONS
    
    def validate_risk_score_only(self, risk_score: int) -> Tuple[bool, int]:
        """
        Quick validation of risk_score field only.
        
        Args:
            risk_score: Risk score to validate
        
        Returns:
            Tuple of (valid, clamped_score)
        """
        try:
            score = int(risk_score)
            if 0 <= score <= 100:
                return True, score
            else:
                return False, max(0, min(100, score))
        except (ValueError, TypeError):
            return False, 50


# Singleton instance
_output_validator = None

def get_output_validator() -> OutputValidator:
    """Get singleton output validator instance."""
    global _output_validator
    if _output_validator is None:
        _output_validator = OutputValidator()
    return _output_validator
