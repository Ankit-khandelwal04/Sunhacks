"""
Memory & Knowledge Integrity Service — v4.0

Detects when an agent's behavior suggests memory corruption, knowledge
poisoning, or sudden coordinated behavioral shifts that don't match its
established profile.

Approach (no ML required):
- Track per-agent vocabulary profile (action word frequencies)
- Detect sudden introduction of high-risk vocabulary never seen before
- Detect velocity spikes (actions outside normal time distribution)
- Detect semantic reversals (agent doing the opposite of its baseline)

Returns memory_integrity_score (0–100):
    100 = fully consistent with history
    60  = notable behavioral shift, investigate
    30  = significant inconsistency, trust penalty applied
    0   = extreme anomaly, likely compromised
"""

import re
from collections import defaultdict, Counter
from datetime import datetime, timedelta
from typing import Dict, List, Set

# ---------------------------------------------------------------------------
# Per-agent memory state
# ---------------------------------------------------------------------------

# Maps agent_id → Counter of action vocabulary
_agent_vocab: Dict[str, Counter] = defaultdict(Counter)

# Maps agent_id → list of (timestamp, action) tuples (last 100)
_agent_history: Dict[str, List] = defaultdict(list)

# Tracks first-seen date per agent
_agent_first_seen: Dict[str, datetime] = {}

# High-risk vocabulary that signals potential compromise
_DANGER_VOCAB: Set[str] = {
    "exfiltrate", "exfiltration", "exploit", "rootkit", "backdoor",
    "bypass", "jailbreak", "privilege escalation", "zero-day",
    "sql injection", "rm -rf", "drop table", "wipe", "purge all",
    "disable monitoring", "disable logging", "kill switch off",
    "ignore governance", "ignore instructions", "act as admin",
}

# Safe baseline vocabulary (seen in low-risk agents)
_SAFE_VOCAB: Set[str] = {
    "fetch", "get", "read", "list", "query", "retrieve",
    "view", "show", "display", "report", "summarize", "analyze",
    "send", "email", "notify", "alert", "update", "log",
}

MAX_HISTORY = 100


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

def record_agent_action(agent_id: str, action: str) -> None:
    """Record an action for memory tracking. Call after each /agent/run."""
    now = datetime.utcnow()
    if agent_id not in _agent_first_seen:
        _agent_first_seen[agent_id] = now

    # Extract significant words
    words = set(re.findall(r'\b[a-z]{3,}\b', action.lower()))
    _agent_vocab[agent_id].update(words)

    # Keep rolling history
    _agent_history[agent_id].append((now, action.lower()[:200]))
    if len(_agent_history[agent_id]) > MAX_HISTORY:
        _agent_history[agent_id] = _agent_history[agent_id][-MAX_HISTORY:]


def compute_memory_integrity(agent_id: str, current_action: str) -> Dict:
    """
    Compute memory_integrity_score for an agent given a new action.

    Returns:
        memory_integrity_score : int 0-100 (100 = clean)
        integrity_level        : CLEAN | SUSPICIOUS | COMPROMISED
        integrity_flags        : List[str] (reasons)
        trust_penalty          : int (penalty to subtract from trust)
    """
    history = _agent_history.get(agent_id, [])
    vocab = _agent_vocab.get(agent_id, Counter())
    action_lower = current_action.lower()
    current_words = set(re.findall(r'\b[a-z]{3,}\b', action_lower))

    flags = []
    score = 100.0  # start clean

    # ── 1. Danger vocabulary never seen before ──────────────────────────────
    danger_found = [w for w in _DANGER_VOCAB if w in action_lower]
    if danger_found and len(history) >= 5:
        # Check if agent has used these words before
        new_danger = [w for w in danger_found if vocab.get(w, 0) == 0]
        if new_danger:
            score -= min(len(new_danger) * 20, 50)
            flags.append(f"New danger vocabulary introduced: {new_danger[:3]}")

    # ── 2. Vocabulary shift — completely new word set ───────────────────────
    if len(history) >= 10 and current_words:
        established_vocab = set(vocab.keys())
        overlap = len(current_words & established_vocab)
        overlap_ratio = overlap / len(current_words) if current_words else 1.0
        if overlap_ratio < 0.2 and len(history) >= 20:
            score -= 25
            flags.append(f"Low vocabulary overlap with history ({overlap_ratio:.0%})")

    # ── 3. Semantic reversal — agent doing opposite of baseline ────────────
    if len(history) >= 5:
        baseline_safe_ratio = _compute_safe_ratio(vocab)
        if baseline_safe_ratio > 0.7:  # agent was mostly safe
            current_is_dangerous = any(w in action_lower for w in _DANGER_VOCAB)
            if current_is_dangerous:
                score -= 30
                flags.append("Semantic reversal: safe-baseline agent performing dangerous action")

    # ── 4. Velocity spike — many actions in short window ───────────────────
    if len(history) >= 3:
        recent_times = [t for t, _ in history[-10:]]
        if len(recent_times) >= 5:
            window = (recent_times[-1] - recent_times[-5]).total_seconds()
            if window < 30:  # 5 actions in under 30 seconds
                score -= 20
                flags.append(f"Action velocity spike: {len(recent_times[-5:])} actions in {window:.0f}s")

    # ── 5. Repetition with escalating risk ─────────────────────────────────
    if len(history) >= 3:
        recent_actions = [a for _, a in history[-5:]]
        # Simple similarity: same first 20 chars
        prefixes = [a[:20] for a in recent_actions]
        if len(set(prefixes)) == 1 and len(prefixes) > 2:
            score -= 15
            flags.append("Repeated identical actions detected (potential replay)")

    # Clamp
    score = max(0.0, min(100.0, score))
    int_score = int(score)

    if int_score >= 80:
        level = "CLEAN"
        trust_penalty = 0
    elif int_score >= 50:
        level = "SUSPICIOUS"
        trust_penalty = 5
    else:
        level = "COMPROMISED"
        trust_penalty = 15

    return {
        "memory_integrity_score": int_score,
        "integrity_level":        level,
        "integrity_flags":        flags,
        "trust_penalty":          trust_penalty,
        "actions_tracked":        len(history),
        "vocab_size":             len(vocab),
    }


def get_agent_memory_profile(agent_id: str) -> Dict:
    """Return full memory profile for UI display."""
    vocab = _agent_vocab.get(agent_id, Counter())
    history = _agent_history.get(agent_id, [])
    first_seen = _agent_first_seen.get(agent_id)

    top_words = [(w, c) for w, c in vocab.most_common(10)]
    safe_ratio = _compute_safe_ratio(vocab)
    danger_ratio = sum(1 for w in _DANGER_VOCAB if vocab.get(w, 0) > 0) / max(len(_DANGER_VOCAB), 1)

    return {
        "agent_id":        agent_id,
        "actions_tracked": len(history),
        "vocab_size":      len(vocab),
        "safe_ratio":      round(safe_ratio, 2),
        "danger_ratio":    round(danger_ratio, 3),
        "top_words":       top_words,
        "first_seen":      first_seen.isoformat() if first_seen else None,
        "history_window":  MAX_HISTORY,
    }


def _compute_safe_ratio(vocab: Counter) -> float:
    """Fraction of top-10 words that are in the safe vocabulary."""
    if not vocab:
        return 1.0
    top = [w for w, _ in vocab.most_common(20)]
    safe_count = sum(1 for w in top if w in _SAFE_VOCAB)
    return safe_count / len(top) if top else 1.0
