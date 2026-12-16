"""Pipeline orchestration: live-first with deterministic fixture fallback."""

from __future__ import annotations

import copy
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents import model_badge, model_string
from claim_ledger import make_audit_record
from config import get_secret

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "data" / "fixtures.json"


def load_fixture_payload() -> dict[str, Any]:
    with FIXTURES.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict) or "draft_sentences" not in payload:
        raise ValueError("hard error: fixture payload is invalid")
    return payload


def _estimate_tokens(*parts: Any) -> int:
    return sum(len(str(part)) // 4 for part in parts)


def _fixture_ledger(
    payload: dict[str, Any], lead: dict[str, Any], sources: list[dict[str, Any]]
) -> dict[str, Any]:
    meta = copy.deepcopy(payload.get("meta", {}))
    meta.update(
        {
            "lead_id": lead.get("lead_id", "lead-001"),
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mode": "fixture",
            "model_badge": "Fixture replay (no key)",
            "calls": 0,
            "estimated_tokens": _estimate_tokens(sources),
            "fallback_events": [],
            "banner": None,
        }
    )
    return {
        "meta": meta,
        "draft_sentences": copy.deepcopy(payload["draft_sentences"]),
        "claims": copy.deepcopy(payload["claims"]),
        "audit_trail": [],
        "timings": copy.deepcopy(payload["timings"]),
        "lead": copy.deepcopy(lead),
        "sources": copy.deepcopy(sources),
        "expected_gate_states": copy.deepcopy(payload.get("expected_gate_states", {})),
    }


def _live_ledger(
    lead: dict[str, Any], sources: list[dict[str, Any]]
) -> dict[str, Any]:
    from crewai import Crew, Process

    from agents import make_agents
    from tasks import build_tasks, normalize_writer_output

    agents = make_agents()
    tasks = build_tasks(agents, lead, sources)
    crew = Crew(
        agents=list(agents.values()),
        tasks=tasks,
        process=Process.sequential,
        verbose=False,
    )
    result = crew.kickoff()
    ledger = normalize_writer_output(result)

    for claim in ledger["claims"]:
        claim.setdefault("source_id", None)
        claim.setdefault("source_span", None)
        claim.setdefault("status", "amber")
        claim.setdefault("reason", "unsourced")
        claim.setdefault("resolution", None)
        claim.setdefault("deleted", False)
    for sentence in ledger["draft_sentences"]:
        sentence.setdefault("deleted", False)

    ledger["meta"].update(
        {
            "lead_id": lead.get("lead_id", "lead-001"),
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mode": "live",
            "model_badge": model_badge(),
            "model": model_string(),
            "calls": len(tasks),
            "estimated_tokens": _estimate_tokens(lead, sources, tasks),
            "fallback_events": [],
            "banner": None,
        }
    )
    ledger["lead"] = copy.deepcopy(lead)
    ledger["sources"] = copy.deepcopy(sources)
    ledger["expected_gate_states"] = {}
    return ledger


def _fallback_ledger(
    payload: dict[str, Any], lead: dict[str, Any], sources: list[dict[str, Any]], exc: Exception
) -> dict[str, Any]:
    ledger = _fixture_ledger(payload, lead, sources)
    message = f"{type(exc).__name__}: {exc}"
    ledger["meta"]["mode"] = "fixture"
    ledger["meta"]["banner"] = f"Live run failed, replaying fixtures. {message}"
    ledger["meta"]["fallback_events"].append(
        {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "error_class": type(exc).__name__,
            "message": str(exc),
            "fallback": "fixture",
        }
    )
    ledger["audit_trail"].append(
        make_audit_record(
            actor="system",
            action="fallback",
            claim_id="-",
            before="live",
            after="fixture",
            note=message,
        )
    )
    return ledger


def run_pipeline(lead: dict[str, Any] | None = None, mode: str = "auto") -> dict[str, Any]:
    """Run the agent pipeline and return one ledger dict.

    ``mode`` is ``auto`` (live when a free key exists), ``fixture``, or ``live``.
    ``DEMO_MODE=fixture`` forces deterministic replay for offline judging.
    """
    payload = load_fixture_payload()
    incoming = dict(lead or {})
    if not incoming.get("lead_id") and not incoming.get("name"):
        incoming = copy.deepcopy(payload["lead"])
    sources = incoming.pop("sources", None) or copy.deepcopy(payload["sources"])
    task_lead = copy.deepcopy(incoming)

    forced_fixture = str(get_secret("DEMO_MODE", "")).strip().lower() in {"fixture", "replay"}
    wants_live = mode == "live" or (
        mode == "auto"
        and not forced_fixture
        and bool(get_secret("GROQ_API_KEY") or get_secret("GEMINI_API_KEY"))
    )

    if not wants_live:
        return _fixture_ledger(payload, incoming, sources)

    try:
        return _live_ledger(task_lead, sources)
    except Exception as exc:  # never crash the demo
        return _fallback_ledger(payload, incoming, sources, exc)
