"""CrewAI agent definitions for LedgerMail live mode.

Imports are lazy so fixture replay runs even when CrewAI is not installed.
"""

from __future__ import annotations

from typing import Any

from config import get_secret


def model_string() -> str:
    """Free-tier model string used by CrewAI via LiteLLM."""
    if get_secret("GROQ_API_KEY"):
        return "groq/llama-3.3-70b-versatile"
    if get_secret("GEMINI_API_KEY"):
        return "gemini/gemini-2.0-flash"
    return "groq/llama-3.3-70b-versatile"  # default; live mode still requires a key


def model_badge() -> str:
    if get_secret("GROQ_API_KEY"):
        return "Live: groq/llama-3.3-70b-versatile"
    if get_secret("GEMINI_API_KEY"):
        return "Live: gemini/gemini-2.0-flash"
    return "Fixture replay (no key)"


def _make_agent(role: str, goal: str, backstory: str) -> Any:
    from crewai import Agent

    kwargs = {
        "role": role,
        "goal": goal,
        "backstory": backstory,
        "allow_delegation": False,
        "verbose": False,
    }
    try:
        return Agent(**kwargs, llm=model_string())
    except TypeError:
        return Agent(**kwargs)


def make_researcher() -> Any:
    return _make_agent(
        role="Lead Researcher",
        goal=(
            "Turn the supplied lead record and source snippets into a compact enrichment "
            "brief. Never invent facts; quote exact source spans."
        ),
        backstory=(
            "You are a careful research assistant. You treat provided text as the only "
            "evidence available and mark anything unstated as unknown."
        ),
    )


def make_scorer() -> Any:
    return _make_agent(
        role="Fit Scorer",
        goal="Score the lead 0-100 for fit and explain the score using only supplied evidence.",
        backstory=(
            "You are a pragmatic revenue analyst. You prefer a defensible medium score to "
            "an inflated one, and you cite the span behind every reason."
        ),
    )


def make_writer() -> Any:
    return _make_agent(
        role="Outreach Writer",
        goal=(
            "Write a personalized first-touch email of at most 140 words with no hype, and "
            "emit a Claim Ledger JSON mapping every sentence to evidence or flagging it red/amber."
        ),
        backstory=(
            "You write plain, specific emails. You never state a fact that the supplied "
            "sources do not support, and you surface contradictions instead of smoothing them over."
        ),
    )


def make_agents() -> dict[str, Any]:
    return {
        "researcher": make_researcher(),
        "scorer": make_scorer(),
        "writer": make_writer(),
    }
