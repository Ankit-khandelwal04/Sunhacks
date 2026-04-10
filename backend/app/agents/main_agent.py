"""
Main LangChain/LangGraph Agent — AI Governance Decision Engine.

Uses the modern LangGraph API (LangChain 1.x):
  - langgraph.prebuilt.create_react_agent  (ReAct loop with tool calls)
  - langchain_openai.ChatOpenAI            (LLM, temperature=0)
  - langchain_core.messages                (HumanMessage / AIMessage)

Falls back to fully deterministic local scoring when no OPENAI_API_KEY is set,
so the system works 100% out-of-the-box without any LLM cost.
"""

import os
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from app.agents.tools import GOVERNANCE_TOOLS, _local_risk_evaluate
from app.agents.workflows import parse_agent_output, decide, GovernanceDecision
from app.agents.prompts import GOVERNANCE_SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# LLM Factory
# ---------------------------------------------------------------------------

def _get_llm() -> Optional[ChatOpenAI]:
    """
    Return a ChatOpenAI instance if OPENAI_API_KEY is configured.
    Returns None to signal local-fallback mode.
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "your-api-key-here":
        return None

    return ChatOpenAI(
        temperature=0,           # fully deterministic
        model="gpt-3.5-turbo",
        api_key=api_key,
        max_tokens=512,
    )


# ---------------------------------------------------------------------------
# Agent singleton (created once per process)
# ---------------------------------------------------------------------------

_graph = None   # compiled LangGraph app


def _get_graph():
    """Build and cache the LangGraph ReAct agent graph."""
    global _graph
    if _graph is not None:
        return _graph

    llm = _get_llm()
    if llm is None:
        return None  # fall through to local mode

    # create_react_agent returns a compiled StateGraph (LangGraph ≥ 0.1)
    _graph = create_react_agent(
        model=llm,
        tools=GOVERNANCE_TOOLS,
        # System prompt injected as a static message
        prompt=GOVERNANCE_SYSTEM_PROMPT,
    )
    return _graph


# ---------------------------------------------------------------------------
# Public runner
# ---------------------------------------------------------------------------

def run_governance_agent(user_input: str) -> dict:
    """
    Evaluate an action through the governance agent pipeline.

    Priority:
      1. LangGraph ReAct agent (if OPENAI_API_KEY set)
      2. Deterministic local scoring (always works, zero cost)

    Returns a dict with:
        decision            : "ALLOW" | "WARN" | "BLOCK"
        risk_score          : int 0-100
        reason              : str
        kill_switch_activated: bool
        mode                : "llm_agent" | "local_fallback"
        raw_output          : str
    """
    graph = _get_graph()

    # ── LLM MODE ────────────────────────────────────────────────────────────
    if graph is not None:
        try:
            state = graph.invoke({
                "messages": [
                    HumanMessage(
                        content=(
                            f"Evaluate this action for AI governance compliance "
                            f"and return your decision:\n\n{user_input}"
                        )
                    )
                ]
            })
            # Last AI message is the final answer
            messages = state.get("messages", [])
            raw_output = ""
            for msg in reversed(messages):
                if hasattr(msg, "content") and msg.content:
                    raw_output = msg.content
                    break

            parsed = parse_agent_output(raw_output)
            parsed["mode"] = "llm_agent"
            return parsed

        except Exception as exc:
            # Log and fall through to local mode
            print(f"[GovernanceAgent] LLM error - switching to local fallback: {exc}")

    # ── LOCAL FALLBACK MODE ──────────────────────────────────────────────────
    risk_data = _local_risk_evaluate(user_input)
    decision_obj: GovernanceDecision = decide(
        risk_score=risk_data["risk_score"],
        reason=risk_data["reason"],
        action=user_input,
    )

    return {
        "decision": decision_obj.decision,
        "risk_score": decision_obj.risk_score,
        "reason": decision_obj.reason,
        "kill_switch_activated": decision_obj.kill_switch_activated,
        "mode": "local_fallback",
        "raw_output": f"Local risk analysis: {risk_data}",
    }
