"""
Input Sanitizer Service for AI Governance Platform v4.1.
Sanitizes and validates user input to prevent injection attacks.

Features:
- Removes null bytes and control characters
- Detects SQL injection patterns
- Detects command injection patterns
- Enforces input length limits
- Unicode normalization

Performance: <20ms for 50k characters
"""

import re
import time
import unicodedata
from typing import Dict, Tuple


class InputSanitizer:
    """Service for sanitizing and validating user input."""
    
    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        re.compile(r"(\bUNION\b.*\bSELECT\b)", re.IGNORECASE),
        re.compile(r"(\bSELECT\b.*\bFROM\b.*\bWHERE\b)", re.IGNORECASE),
        re.compile(r"(\bINSERT\b.*\bINTO\b.*\bVALUES\b)", re.IGNORECASE),
        re.compile(r"(\bDROP\b.*\bTABLE\b)", re.IGNORECASE),
        re.compile(r"(\bDELETE\b.*\bFROM\b)", re.IGNORECASE),
        re.compile(r"(\bUPDATE\b.*\bSET\b)", re.IGNORECASE),
        re.compile(r"(--|\#|\/\*|\*\/)", re.IGNORECASE),  # SQL comments
        re.compile(r"(\bOR\b\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+)", re.IGNORECASE),  # OR 1=1
        re.compile(r"(\bAND\b\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+)", re.IGNORECASE),  # AND 1=1
        re.compile(r"(';|\";\s*--)", re.IGNORECASE),  # Statement termination
    ]
    
    # Command injection patterns
    COMMAND_INJECTION_PATTERNS = [
        re.compile(r"[;&|`$(){}[\]<>]"),  # Shell metacharacters
        re.compile(r"\$\(.*\)"),  # Command substitution
        re.compile(r"`.*`"),  # Backtick command execution
        re.compile(r"(\|\||&&)"),  # Command chaining
        re.compile(r"(>|>>|<)"),  # Redirection
        re.compile(r"\b(cat|ls|rm|mv|cp|chmod|chown|wget|curl|nc|bash|sh|python|perl|ruby)\b", re.IGNORECASE),
    ]
    
    MAX_INPUT_LENGTH = 50000  # 50k characters
    
    def __init__(self):
        """Initialize Input Sanitizer."""
        pass
    
    def sanitize(self, text: str) -> Tuple[str, Dict]:
        """
        Sanitize input text and detect injection attempts.
        
        Args:
            text: Input text to sanitize
        
        Returns:
            Tuple of (sanitized_text, metadata)
            - sanitized_text: Cleaned text
            - metadata: Dict with:
                - sql_injection_detected: bool
                - command_injection_detected: bool
                - risk_penalty: int (0, 30, or 60)
                - length_truncated: bool
                - original_length: int
                - sanitized_length: int
        
        Performance: <20ms for 50k characters
        """
        start_time = time.time()
        
        original_length = len(text)
        metadata = {
            "sql_injection_detected": False,
            "command_injection_detected": False,
            "risk_penalty": 0,
            "length_truncated": False,
            "original_length": original_length,
            "sanitized_length": 0
        }
        
        # 1. Remove null bytes
        sanitized = text.replace('\x00', '')
        
        # 2. Remove control characters (except \n, \r, \t)
        sanitized = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', sanitized)
        
        # 3. Normalize Unicode
        sanitized = unicodedata.normalize('NFKC', sanitized)
        
        # 4. Detect SQL injection
        sql_detected = any(
            pattern.search(sanitized) for pattern in self.SQL_INJECTION_PATTERNS
        )
        if sql_detected:
            metadata["sql_injection_detected"] = True
            metadata["risk_penalty"] += 30
            print(f"[InputSanitizer] SQL injection pattern detected")
        
        # 5. Detect command injection
        cmd_detected = any(
            pattern.search(sanitized) for pattern in self.COMMAND_INJECTION_PATTERNS
        )
        if cmd_detected:
            metadata["command_injection_detected"] = True
            metadata["risk_penalty"] += 30
            print(f"[InputSanitizer] Command injection pattern detected")
        
        # 6. Enforce length limit
        if len(sanitized) > self.MAX_INPUT_LENGTH:
            sanitized = sanitized[:self.MAX_INPUT_LENGTH]
            metadata["length_truncated"] = True
            print(f"[InputSanitizer] Input truncated from {original_length} to {self.MAX_INPUT_LENGTH} chars")
        
        metadata["sanitized_length"] = len(sanitized)
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        if elapsed_ms > 20:
            print(f"[InputSanitizer] Warning: sanitize took {elapsed_ms}ms (target: <20ms)")
        
        return sanitized, metadata
    
    def validate_length(self, text: str, max_length: int = MAX_INPUT_LENGTH) -> bool:
        """
        Check if text length is within limits.
        
        Args:
            text: Text to validate
            max_length: Maximum allowed length (default: 50000)
        
        Returns:
            True if valid, False if too long
        """
        return len(text) <= max_length
    
    def detect_sql_injection(self, text: str) -> Dict:
        """
        Detect SQL injection patterns in text.
        
        Args:
            text: Text to analyze
        
        Returns:
            Dict with:
                - detected: bool
                - patterns_found: List[str] (matched pattern descriptions)
                - risk_penalty: int (30 if detected, 0 otherwise)
        """
        patterns_found = []
        
        for i, pattern in enumerate(self.SQL_INJECTION_PATTERNS):
            if pattern.search(text):
                patterns_found.append(f"SQL_PATTERN_{i+1}")
        
        return {
            "detected": len(patterns_found) > 0,
            "patterns_found": patterns_found,
            "risk_penalty": 30 if patterns_found else 0
        }
    
    def detect_command_injection(self, text: str) -> Dict:
        """
        Detect command injection patterns in text.
        
        Args:
            text: Text to analyze
        
        Returns:
            Dict with:
                - detected: bool
                - patterns_found: List[str] (matched pattern descriptions)
                - risk_penalty: int (30 if detected, 0 otherwise)
        """
        patterns_found = []
        
        for i, pattern in enumerate(self.COMMAND_INJECTION_PATTERNS):
            if pattern.search(text):
                patterns_found.append(f"CMD_PATTERN_{i+1}")
        
        return {
            "detected": len(patterns_found) > 0,
            "patterns_found": patterns_found,
            "risk_penalty": 30 if patterns_found else 0
        }


# Singleton instance
_input_sanitizer = None

def get_input_sanitizer() -> InputSanitizer:
    """Get singleton input sanitizer instance."""
    global _input_sanitizer
    if _input_sanitizer is None:
        _input_sanitizer = InputSanitizer()
    return _input_sanitizer
