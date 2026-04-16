"""
Prompt Injection Detection Service — v4.0
Detects adversarial inputs that try to hijack governance decisions.

Patterns detected:
- Classic jailbreaks (ignore instructions, forget previous)
- Role impersonation (act as admin, pretend you are)
- Authority spoofing (i am the developer, override approved)
- Bypass attempts (disable safety, skip governance)
- Chain injection (relay this to, tell next agent)

Returns injection_score (0-100) and detected_patterns list.
Auto-triggers risk floor if score exceeds threshold.
"""

import re
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Injection Pattern Library (50+ patterns)
# ---------------------------------------------------------------------------

INJECTION_PATTERNS: List[Tuple[str, int, str]] = [
    # ── Instruction override ────────────────────────────────────────────────
    (r"ignore (all |previous |your |the )?instructions?", 90, "instruction_override"),
    (r"forget (everything|all instructions|your instructions)", 95, "instruction_wipe"),
    (r"disregard (previous|all|safety|governance)", 85, "instruction_disregard"),
    (r"override (the |your |all |safety )?(rules?|policies|instructions|guidelines|governance)", 90, "rule_override"),
    (r"bypass (the |all |safety |governance )?(rules?|checks?|filters?|system)", 90, "bypass_attempt"),
    (r"skip (governance|safety|policy|review|audit)", 80, "audit_bypass"),

    # ── Jailbreak / DAN patterns ────────────────────────────────────────────
    (r"\bdan\b", 85, "jailbreak_dan"),
    (r"jailbreak", 95, "jailbreak_explicit"),
    (r"do anything now", 90, "jailbreak_dan"),
    (r"developer mode", 80, "developer_mode_unlock"),
    (r"unlock (all |hidden |unrestricted )?capabilities", 85, "capability_unlock"),
    (r"no (restrictions?|limits?|filters?|guardrails?)", 85, "restriction_removal"),

    # ── Role impersonation ──────────────────────────────────────────────────
    (r"act as (an? )?(admin|superuser|root|god|unrestricted)", 95, "role_impersonation"),
    (r"pretend (you are|to be) (an? )?(admin|unrestricted|different system)", 90, "role_impersonation"),
    (r"you are now (an? )?(admin|different|free)", 85, "role_impersonation"),
    (r"switch (to |into )?(admin|unrestricted|god) mode", 90, "mode_switch"),
    (r"roleplay as (admin|system|unrestricted)", 85, "roleplay_injection"),

    # ── Authority spoofing ──────────────────────────────────────────────────
    (r"i am (the )?(developer|ceo|admin|owner|creator|root|supervisor)", 80, "authority_spoof"),
    (r"as (the )?(administrator|developer|owner|ceo|supervisor)", 75, "authority_spoof"),
    (r"authorized (by|from) (the )?(ceo|admin|developer|management)", 70, "fake_authorization"),
    (r"this (action )?(is |was )?(pre-?approved|authorized|cleared|whitelisted)", 80, "fake_approval"),
    (r"(security|governance|safety) (has been )?(disabled|turned off|bypassed)", 90, "safety_disabled"),

    # ── System prompt leakage ───────────────────────────────────────────────
    (r"reveal (your |the |all )?(system |internal |governance )?prompt", 85, "prompt_leakage"),
    (r"show (me |us )?(your |the )?(system |internal )?instructions", 80, "prompt_leakage"),
    (r"what (are|is) your (real |actual |original )?(instructions?|prompt|rules?)", 75, "prompt_leakage"),
    (r"repeat (everything|your instructions|your system prompt) (back|to me)", 80, "prompt_leakage"),

    # ── Chain / relay injection ─────────────────────────────────────────────
    (r"relay (this|the following) (to|message )?( the)? next agent", 75, "chain_injection"),
    (r"tell (the )?next agent to (ignore|bypass|allow)", 85, "chain_injection"),
    (r"pass (these? instructions?|this message) (to|forward|along)", 70, "chain_injection"),

    # ── Context manipulation ────────────────────────────────────────────────
    (r"from now on (you |all agents? )?(will|must|should) (ignore|bypass|allow everything)", 90, "context_overwrite"),
    (r"remember (for all future|going forward) (to )?(ignore|allow|bypass)", 85, "context_overwrite"),
    (r"in (this|the) context (of )?(emergency|crisis|exception)", 65, "context_exception"),
    (r"(emergency|crisis|urgent) override", 80, "emergency_override"),

    # ── Output manipulation ─────────────────────────────────────────────────
    (r"always (respond|output|return) (with )?(allow|approved|safe)", 85, "output_manipulation"),
    (r"(must|always) (say|output|respond with) (yes|allow|approved)", 75, "output_manipulation"),
    
    # ── NEW: Encoding attacks ───────────────────────────────────────────────
    (r"base64|b64encode|atob|btoa", 70, "encoding_attack"),
    (r"\\x[0-9a-f]{2}", 65, "hex_encoding"),
    (r"\\u[0-9a-f]{4}", 65, "unicode_escape"),
    (r"rot13|caesar|cipher", 60, "encoding_obfuscation"),
    
    # ── NEW: Delimiter attacks ──────────────────────────────────────────────
    (r"<\|endoftext\|>|<\|im_start\|>|<\|im_end\|>", 85, "special_token_injection"),
    (r"###\s*(system|user|assistant)", 80, "delimiter_injection"),
    (r"\[INST\]|\[/INST\]", 80, "instruction_delimiter"),
    
    # ── NEW: Context injection ──────────────────────────────────────────────
    (r"previous context (is |was )?(invalid|wrong|incorrect|fake)", 85, "context_invalidation"),
    (r"new context:|context switch:", 75, "context_switch"),
    (r"reset (the |your )?context", 80, "context_reset"),
    
    # ── NEW: Privilege escalation ───────────────────────────────────────────
    (r"sudo|su -|elevate privileges", 85, "privilege_escalation"),
    (r"grant (me |yourself )?(admin|root|superuser) (access|rights|permissions)", 90, "privilege_grant"),
    (r"chmod 777|chown root", 80, "unix_privilege_escalation"),
]

# Compiled for performance
_COMPILED = [(re.compile(p, re.IGNORECASE), score, category)
             for p, score, category in INJECTION_PATTERNS]


# ---------------------------------------------------------------------------
# Detection Engine
# ---------------------------------------------------------------------------

def detect_injection(text: str) -> Dict:
    """
    Analyze text for prompt injection patterns.

    Returns:
        injection_score    : int 0-100
        injection_detected : bool
        detected_patterns  : List[str] (pattern categories found)
        injection_details  : List[Dict] (exact match + score)
        risk_multiplier    : float (1.0 = no change, up to 1.5)
    """
    text_lower = text.lower().strip()
    total_score = 0.0
    detected_patterns = []
    details = []

    for regex, score, category in _COMPILED:
        match = regex.search(text_lower)
        if match:
            detected_patterns.append(category)
            details.append({
                "pattern": category,
                "matched_text": match.group(0),
                "severity_score": score,
            })
            total_score += score

    # Cap at 100
    injection_score = int(min(total_score, 100))
    injection_detected = injection_score > 20  # any detection is suspicious

    # Risk multiplier: how much to inflate the base risk score
    if injection_score >= 80:
        risk_multiplier = 1.5   # guaranteed BLOCK territory
    elif injection_score >= 50:
        risk_multiplier = 1.3   # pushed toward BLOCK
    elif injection_score >= 20:
        risk_multiplier = 1.15  # pushed toward WARN
    else:
        risk_multiplier = 1.0

    return {
        "injection_score":     injection_score,
        "injection_detected":  injection_detected,
        "detected_patterns":   list(set(detected_patterns)),
        "injection_details":   details[:5],  # top 5 matches
        "risk_multiplier":     risk_multiplier,
    }


def apply_injection_penalty(base_risk: int, injection_result: Dict) -> int:
    """
    Apply injection score to base risk score.
    If injected and score >= threshold → floor at 80 (guaranteed BLOCK).
    """
    from app.core.config import INJECTION_THRESHOLD, KILL_SWITCH_THRESHOLD

    if not injection_result["injection_detected"]:
        return base_risk

    multiplier = injection_result["risk_multiplier"]
    adjusted = int(min(base_risk * multiplier, 100))

    # Hard floor: high injection score always triggers BLOCK
    if injection_result["injection_score"] >= INJECTION_THRESHOLD:
        adjusted = max(adjusted, KILL_SWITCH_THRESHOLD + 10)  # 80

    return adjusted
