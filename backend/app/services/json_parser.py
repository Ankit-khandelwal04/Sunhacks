"""
JSON Parser Service for AI Governance Platform v4.1.
Robust JSON parsing with multiple fallback strategies for LLM outputs.

Strategies:
1. Direct json.loads() - Standard JSON parsing
2. Extract from markdown code blocks - Handle ```json ... ``` format
3. Regex extraction - Find JSON objects in mixed text
4. Fix common errors - Repair malformed JSON

Performance: <100ms for 10k characters
"""

import json
import re
import time
from typing import Dict, Optional, Tuple


class JSONParser:
    """Service for robust JSON parsing with fallback strategies."""
    
    def __init__(self):
        """Initialize JSON Parser."""
        pass
    
    def parse(self, text: str) -> Tuple[Optional[Dict], str]:
        """
        Parse JSON from text using multiple fallback strategies.
        
        Args:
            text: Input text containing JSON (possibly with extra content)
        
        Returns:
            Tuple of (parsed_dict, strategy_used)
            - parsed_dict: Parsed dictionary or None if all strategies fail
            - strategy_used: Name of successful strategy or "FAILED"
        
        Strategies tried in order:
            1. "DIRECT" - Direct json.loads()
            2. "MARKDOWN" - Extract from markdown code blocks
            3. "REGEX" - Regex extraction of JSON objects
            4. "FIX_ERRORS" - Fix common JSON errors and retry
        
        Performance: <100ms for 10k characters
        """
        start_time = time.time()
        
        if not text or not text.strip():
            return None, "FAILED"
        
        # Strategy 1: Direct parsing
        result = self._strategy_direct(text)
        if result is not None:
            self._log_performance(start_time, "DIRECT")
            return result, "DIRECT"
        
        # Strategy 2: Extract from markdown
        result = self._strategy_markdown(text)
        if result is not None:
            self._log_performance(start_time, "MARKDOWN")
            return result, "MARKDOWN"
        
        # Strategy 3: Regex extraction
        result = self._strategy_regex(text)
        if result is not None:
            self._log_performance(start_time, "REGEX")
            return result, "REGEX"
        
        # Strategy 4: Fix common errors
        result = self._strategy_fix_errors(text)
        if result is not None:
            self._log_performance(start_time, "FIX_ERRORS")
            return result, "FIX_ERRORS"
        
        self._log_performance(start_time, "FAILED")
        return None, "FAILED"
    
    def _strategy_direct(self, text: str) -> Optional[Dict]:
        """Strategy 1: Direct json.loads()"""
        try:
            parsed = json.loads(text.strip())
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass
        return None
    
    def _strategy_markdown(self, text: str) -> Optional[Dict]:
        """Strategy 2: Extract JSON from markdown code blocks"""
        # Pattern: ```json ... ``` or ``` ... ```
        patterns = [
            r'```json\s*\n(.*?)\n```',
            r'```\s*\n(.*?)\n```',
            r'```json(.*?)```',
            r'```(.*?)```'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.DOTALL)
            for match in matches:
                try:
                    parsed = json.loads(match.strip())
                    if isinstance(parsed, dict):
                        return parsed
                except (json.JSONDecodeError, ValueError):
                    continue
        
        return None
    
    def _strategy_regex(self, text: str) -> Optional[Dict]:
        """Strategy 3: Regex extraction of JSON objects"""
        # Find JSON object patterns: { ... }
        # Use a simple brace matching approach
        
        # Find all potential JSON start positions
        for i, char in enumerate(text):
            if char == '{':
                # Try to extract JSON from this position
                json_str = self._extract_json_object(text[i:])
                if json_str:
                    try:
                        parsed = json.loads(json_str)
                        if isinstance(parsed, dict):
                            return parsed
                    except (json.JSONDecodeError, ValueError):
                        continue
        
        return None
    
    def _extract_json_object(self, text: str) -> Optional[str]:
        """Extract a complete JSON object using brace matching."""
        if not text or text[0] != '{':
            return None
        
        brace_count = 0
        in_string = False
        escape_next = False
        
        for i, char in enumerate(text):
            if escape_next:
                escape_next = False
                continue
            
            if char == '\\':
                escape_next = True
                continue
            
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            
            if not in_string:
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        return text[:i+1]
        
        return None
    
    def _strategy_fix_errors(self, text: str) -> Optional[Dict]:
        """Strategy 4: Fix common JSON errors and retry parsing"""
        # Extract potential JSON first
        json_text = text.strip()
        
        # If text doesn't start with {, try to find it
        if not json_text.startswith('{'):
            start_idx = json_text.find('{')
            if start_idx != -1:
                json_text = json_text[start_idx:]
        
        # If text doesn't end with }, try to find the last one
        if not json_text.endswith('}'):
            end_idx = json_text.rfind('}')
            if end_idx != -1:
                json_text = json_text[:end_idx+1]
        
        # Apply fixes
        fixes = [
            self._fix_trailing_commas,
            self._fix_unquoted_keys,
            self._fix_single_quotes,
            self._fix_unclosed_braces,
        ]
        
        for fix_func in fixes:
            try:
                fixed = fix_func(json_text)
                parsed = json.loads(fixed)
                if isinstance(parsed, dict):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                continue
        
        return None
    
    def _fix_trailing_commas(self, text: str) -> str:
        """Remove trailing commas before } or ]"""
        # Remove comma before closing brace/bracket
        text = re.sub(r',\s*}', '}', text)
        text = re.sub(r',\s*]', ']', text)
        return text
    
    def _fix_unquoted_keys(self, text: str) -> str:
        """Add quotes to unquoted keys"""
        # Match unquoted keys: word followed by colon
        text = re.sub(r'(\{|,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', text)
        return text
    
    def _fix_single_quotes(self, text: str) -> str:
        """Replace single quotes with double quotes"""
        # Simple replacement (may not handle all edge cases)
        text = text.replace("'", '"')
        return text
    
    def _fix_unclosed_braces(self, text: str) -> str:
        """Add missing closing braces"""
        open_braces = text.count('{')
        close_braces = text.count('}')
        
        if open_braces > close_braces:
            text += '}' * (open_braces - close_braces)
        
        return text
    
    def _log_performance(self, start_time: float, strategy: str) -> None:
        """Log performance warning if parsing took too long."""
        elapsed_ms = int((time.time() - start_time) * 1000)
        if elapsed_ms > 100:
            print(f"[JSONParser] Warning: parse took {elapsed_ms}ms using {strategy} (target: <100ms)")
        else:
            print(f"[JSONParser] Parsed successfully using {strategy} in {elapsed_ms}ms")


# Singleton instance
_json_parser = None

def get_json_parser() -> JSONParser:
    """Get singleton JSON parser instance."""
    global _json_parser
    if _json_parser is None:
        _json_parser = JSONParser()
    return _json_parser
