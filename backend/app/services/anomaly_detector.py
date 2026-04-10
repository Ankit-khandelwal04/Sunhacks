"""
Anomaly Detection Service.

Pure-function module that analyses a list of AgentLog objects
and returns a list of human-readable anomaly descriptions.

Detections
──────────
1. Loop detection      — same action repeated consecutively ≥ 3 times.
2. Activity spike      — total actions in batch exceed 2× the norm (20).
3. Unusual tool usage  — a single tool dominates > 80 % of activity.
"""

from __future__ import annotations

from app.models.log import AgentLog

# ── Tunable constants ─────────────────────────────────────
_LOOP_CONSECUTIVE = 3
_SPIKE_NORM = 20
_SPIKE_FACTOR = 2
_TOOL_DOMINANCE = 0.80


def detect_anomalies(logs: list[AgentLog]) -> list[str]:
    """Return a list of anomaly descriptions (empty list = clean)."""
    anomalies: list[str] = []

    if not logs:
        return anomalies

    # ── 1. Loop detection ─────────────────────────────────
    sorted_logs = sorted(logs, key=lambda l: l.timestamp)
    streak = 1
    for i in range(1, len(sorted_logs)):
        if sorted_logs[i].action == sorted_logs[i - 1].action:
            streak += 1
            if streak >= _LOOP_CONSECUTIVE:
                anomalies.append(
                    f"Loop detected: '{sorted_logs[i].action}' repeated "
                    f"{streak} times consecutively"
                )
                break
        else:
            streak = 1

    # ── 2. Activity spike ─────────────────────────────────
    if len(logs) >= _SPIKE_NORM * _SPIKE_FACTOR:
        anomalies.append(
            f"Activity spike: {len(logs)} actions (norm ≈ {_SPIKE_NORM})"
        )

    # ── 3. Unusual tool usage ─────────────────────────────
    tool_counts: dict[str, int] = {}
    for log in logs:
        if log.tool:
            tool_counts[log.tool] = tool_counts.get(log.tool, 0) + 1
    total_tool_uses = sum(tool_counts.values())
    if total_tool_uses > 0:
        for tool, count in tool_counts.items():
            if count / total_tool_uses > _TOOL_DOMINANCE:
                pct = count / total_tool_uses * 100
                anomalies.append(
                    f"Unusual tool dominance: '{tool}' used {pct:.0f}% of the time"
                )

    return anomalies
