"""
Main LangChain/LangGraph Agent — AI Governance Decision Engine.

Uses the modern LangGraph API (LangChain 1.x):
  - langgraph.prebuilt.create_react_agent  (ReAct loop with tool calls)
  - langchain_ollama.ChatOllama            (Local Chat LLM via Ollama)
  - langchain_core.messages                (HumanMessage / AIMessage)

Falls back to fully deterministic local scoring when Ollama is unavailable,
so the system works 100% out-of-the-box without any LLM dependency.
"""

import os
from typing import Optional

try:
    from langchain_ollama import ChatOllama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    ChatOllama = None

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from app.agents.tools import GOVERNANCE_TOOLS, _local_risk_evaluate
from app.agents.workflows import parse_agent_output, decide, GovernanceDecision
from app.agents.prompts import GOVERNANCE_SYSTEM_PROMPT
from app.services.ollama_service import ollama_service
from app.services.rag_engine import get_rag_engine


# ---------------------------------------------------------------------------
# LLM Factory
# ---------------------------------------------------------------------------

def _get_llm() -> Optional[ChatOllama]:
    """
    Return a ChatOllama instance if Ollama is available.
    Returns None to signal local-fallback mode.
    
    Validates: Requirements 1.1, 1.2, 1.3
    """
    if not OLLAMA_AVAILABLE or not ollama_service.is_available():
        return None

    return ChatOllama(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        model=os.getenv("OLLAMA_MODEL", "phi3:mini"),
        temperature=0,           # fully deterministic
        num_predict=512,         # max_tokens equivalent
    )


# ---------------------------------------------------------------------------
# Agent singleton (created once per process)
# ---------------------------------------------------------------------------

_graph = None   # compiled LangGraph app
_graph_config = None  # track config to detect changes


def _get_graph():
    """Build and cache the LangGraph ReAct agent graph."""
    global _graph, _graph_config
    
    # Check if config has changed
    current_config = {
        "base_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        "model": os.getenv("OLLAMA_MODEL", "phi3:mini"),
    }
    
    # Invalidate cache if config changed
    if _graph_config != current_config:
        _graph = None
        _graph_config = current_config
    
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


def invalidate_graph_cache():
    """Force recreation of the agent graph on next invocation."""
    global _graph, _graph_config
    _graph = None
    _graph_config = None


# ---------------------------------------------------------------------------
# Public runner
# ---------------------------------------------------------------------------

def run_governance_agent(user_input: str, enable_rag: bool = True) -> dict:
    """
    Evaluate an action through the governance agent pipeline.

    Priority:
      1. LangGraph ReAct agent (if OPENAI_API_KEY set)
      2. Deterministic local scoring (always works, zero cost)

    Args:
        user_input: The action to evaluate
        enable_rag: Whether to use RAG for policy retrieval (default: True)

    Returns a dict with:
        decision            : "ALLOW" | "WARN" | "BLOCK"
        risk_score          : int 0-100
        reason              : str
        kill_switch_activated: bool
        mode                : "llm_agent" | "local_fallback"
        raw_output          : str
        rag_policies        : List[Dict] (if RAG enabled)
    """
    # Check if RAG is enabled via environment variable
    enable_rag = enable_rag and os.getenv("OLLAMA_ENABLE_RAG", "true").lower() == "true"
    
    # Build prompt with optional RAG enhancement
    prompt = GOVERNANCE_SYSTEM_PROMPT
    rag_policies = []
    
    if enable_rag:
        try:
            rag_engine = get_rag_engine()
            rag_result = rag_engine.build_governance_prompt(
                user_input=user_input,
                base_prompt=GOVERNANCE_SYSTEM_PROMPT,
                enable_rag=True,
                max_tokens=4096
            )
            prompt = rag_result["prompt"]
            rag_policies = rag_result.get("rag_policies", [])
        except Exception as e:
            print(f"[GovernanceAgent] RAG enhancement failed, using base prompt: {e}")
    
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

            parsed = parse_agent_output(raw_output, agent_id="unknown")
            parsed["mode"] = "llm_agent"
            parsed["rag_policies"] = rag_policies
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
        "rag_policies": rag_policies,
    }
