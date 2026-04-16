"""
PII Redactor Service for AI Governance Platform v4.1.
Detects and redacts Personally Identifiable Information (PII) from text.

Supports:
- Email addresses
- Phone numbers (US and international formats)
- Credit card numbers
- Social Security Numbers (SSN)

Performance: <10ms for 10k characters
"""

import os
import re
import time
from typing import Dict, List, Tuple


class PIIRedactor:
    """Service for detecting and redacting PII from text."""
    
    # Regex patterns for PII detection
    EMAIL_PATTERN = re.compile(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    )
    
    PHONE_PATTERN = re.compile(
        r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b'
    )
    
    # Credit card: 13-19 digits with optional spaces/dashes
    CREDIT_CARD_PATTERN = re.compile(
        r'\b(?:\d{4}[-\s]?){3}\d{4,7}\b'
    )
    
    # SSN: XXX-XX-XXXX format
    SSN_PATTERN = re.compile(
        r'\b\d{3}-\d{2}-\d{4}\b'
    )
    
    def __init__(self):
        """Initialize PII Redactor with configuration."""
        self.enabled = os.getenv("OLLAMA_ENABLE_PII_REDACTION", "true").lower() == "true"
    
    def detect_pii(self, text: str) -> Dict[str, int]:
        """
        Detect PII in text and return counts by type.
        
        Args:
            text: Input text to scan for PII
        
        Returns:
            Dict with counts: {
                "emails": int,
                "phones": int,
                "credit_cards": int,
                "ssns": int,
                "total": int
            }
        
        Performance: <10ms for 10k characters
        """
        start_time = time.time()
        
        if not self.enabled:
            return {
                "emails": 0,
                "phones": 0,
                "credit_cards": 0,
                "ssns": 0,
                "total": 0
            }
        
        email_count = len(self.EMAIL_PATTERN.findall(text))
        phone_count = len(self.PHONE_PATTERN.findall(text))
        cc_count = len(self._find_valid_credit_cards(text))
        ssn_count = len(self.SSN_PATTERN.findall(text))
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        if elapsed_ms > 10:
            print(f"[PIIRedactor] Warning: detect_pii took {elapsed_ms}ms (target: <10ms)")
        
        return {
            "emails": email_count,
            "phones": phone_count,
            "credit_cards": cc_count,
            "ssns": ssn_count,
            "total": email_count + phone_count + cc_count + ssn_count
        }
    
    def redact_pii(self, text: str) -> Tuple[str, Dict[str, int]]:
        """
        Redact PII from text, replacing with redaction tokens.
        
        Args:
            text: Input text to redact PII from
        
        Returns:
            Tuple of (redacted_text, pii_counts)
            - redacted_text: Text with PII replaced by tokens
            - pii_counts: Dict with counts by PII type
        
        Redaction format:
            - Emails: "jo***@gmail.com" (first 2 chars + *** + domain)
            - Phones: "***-***-1234" (last 4 digits visible)
            - Credit cards: "****-****-****-1234" (last 4 digits visible)
            - SSNs: "***-**-1234" (last 4 digits visible)
        
        Performance: <10ms for 10k characters
        """
        start_time = time.time()
        
        if not self.enabled:
            return text, {
                "emails": 0,
                "phones": 0,
                "credit_cards": 0,
                "ssns": 0,
                "total": 0
            }
        
        redacted = text
        counts = {"emails": 0, "phones": 0, "credit_cards": 0, "ssns": 0}
        
        # Redact emails
        def redact_email(match):
            counts["emails"] += 1
            email = match.group(0)
            parts = email.split('@')
            if len(parts) == 2:
                username = parts[0]
                if len(username) > 2:
                    return f"{username[:2]}***@{parts[1]}"
                else:
                    return f"***@{parts[1]}"
            return "[EMAIL_REDACTED]"
        
        redacted = self.EMAIL_PATTERN.sub(redact_email, redacted)
        
        # Redact phones
        def redact_phone(match):
            counts["phones"] += 1
            # Keep last 4 digits
            return f"***-***-{match.group(3)}"
        
        redacted = self.PHONE_PATTERN.sub(redact_phone, redacted)
        
        # Redact credit cards
        def redact_cc(match):
            counts["credit_cards"] += 1
            cc = match.group(0).replace(' ', '').replace('-', '')
            if len(cc) >= 4:
                return f"****-****-****-{cc[-4:]}"
            return "[CC_REDACTED]"
        
        # Only redact valid credit cards
        for cc_match in self._find_valid_credit_cards(redacted):
            redacted = redacted.replace(cc_match, redact_cc(re.match(r'.*', cc_match)))
        
        # Redact SSNs
        def redact_ssn(match):
            counts["ssns"] += 1
            ssn = match.group(0)
            parts = ssn.split('-')
            if len(parts) == 3:
                return f"***-**-{parts[2]}"
            return "[SSN_REDACTED]"
        
        redacted = self.SSN_PATTERN.sub(redact_ssn, redacted)
        
        counts["total"] = sum(counts.values())
        
        elapsed_ms = int((time.time() - start_time) * 1000)
        if elapsed_ms > 10:
            print(f"[PIIRedactor] Warning: redact_pii took {elapsed_ms}ms (target: <10ms)")
        
        if counts["total"] > 0:
            print(f"[PIIRedactor] Redacted {counts['total']} PII instances: {counts}")
        
        return redacted, counts
    
    def _find_valid_credit_cards(self, text: str) -> List[str]:
        """
        Find valid credit card numbers using Luhn algorithm.
        
        Args:
            text: Text to search for credit cards
        
        Returns:
            List of valid credit card number strings
        """
        potential_cards = self.CREDIT_CARD_PATTERN.findall(text)
        valid_cards = []
        
        for card in potential_cards:
            # Remove spaces and dashes
            digits = card.replace(' ', '').replace('-', '')
            
            # Check length (13-19 digits for valid cards)
            if not (13 <= len(digits) <= 19):
                continue
            
            # Luhn algorithm validation
            if self._luhn_check(digits):
                valid_cards.append(card)
        
        return valid_cards
    
    def _luhn_check(self, card_number: str) -> bool:
        """
        Validate credit card number using Luhn algorithm.
        
        Args:
            card_number: Card number string (digits only)
        
        Returns:
            True if valid, False otherwise
        """
        try:
            digits = [int(d) for d in card_number]
        except ValueError:
            return False
        
        # Reverse and process
        checksum = 0
        for i, digit in enumerate(reversed(digits)):
            if i % 2 == 1:  # Every second digit from right
                digit *= 2
                if digit > 9:
                    digit -= 9
            checksum += digit
        
        return checksum % 10 == 0


# Singleton instance
_pii_redactor = None

def get_pii_redactor() -> PIIRedactor:
    """Get singleton PII redactor instance."""
    global _pii_redactor
    if _pii_redactor is None:
        _pii_redactor = PIIRedactor()
    return _pii_redactor
