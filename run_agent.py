"""Pipeline orchestration: live-first with deterministic fixture fallback."""

from __future__ import annotations

import copy
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents import model_badge, model_string
from claim_ledger import make_audit_record, validate_live_ledger
from config import get_secret, groq_model
from models import audited_text, label_for_claim, word_count

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "data" / "fixtures.json"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
FALLBACK_GROQ_MODEL = "openai/gpt-oss-20b"
USER_AGENT = "LedgerMail/1.0"


class _ModelNotFound(Exception):
    pass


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


def _finalize_live_ledger(
    ledger: dict[str, Any],
    lead: dict[str, Any],
    sources: list[dict[str, Any]],
    calls: int,
    tokens: int,
    transport: str,
    model: str,
) -> dict[str, Any]:
    for claim in ledger["claims"]:
        claim.setdefault("source_id", None)
        claim.setdefault("source_span", None)
        claim.setdefault("status", "amber")
        claim.setdefault("reason", "unsourced")
        claim.setdefault("resolution", None)
        claim.setdefault("deleted", False)
        claim["label"] = label_for_claim(claim)
    for sentence in ledger["draft_sentences"]:
        sentence.setdefault("deleted", False)
        sentence.setdefault("audited_text", sentence["text"])
    if word_count(ledger) > 140:
        raise ValueError("live draft exceeds 140 words")
    error = validate_live_ledger(ledger, sources)
    if error:
        raise ValueError(error)

    ledger["meta"].update(
        {
            "lead_id": lead.get("lead_id", "lead-001"),
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mode": "live",
            "model_badge": f"Live: groq/{model}",
            "model": f"groq/{model}",
            "calls": calls,
            "estimated_tokens": tokens,
            "transport": transport,
            "fallback_events": [],
            "banner": None,
        }
    )
    ledger["lead"] = copy.deepcopy(lead)
    ledger["sources"] = copy.deepcopy(sources)
    ledger["expected_gate_states"] = {}
    return ledger


def _post_groq(payload: dict[str, Any], key: str) -> dict[str, Any]:
    request = urllib.request.Request(
        GROQ_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode(errors="ignore")
        if exc.code == 404 or "model_not_found" in raw.lower():
            raise _ModelNotFound(payload["model"]) from exc
        raise RuntimeError(f"Groq request failed: HTTP {exc.code}") from exc
    except Exception as exc:
        raise RuntimeError(f"Groq request failed: {type(exc).__name__}") from exc


def _message_content(data: dict[str, Any]) -> str:
    # Reasoning models may return text in a separate `reasoning` field. It is not
    # the deliverable; only `content` is used as the draft/ledger output.
    message = data["choices"][0]["message"]
    return str(message.get("content") or "").strip()


def _direct_groq_ledger(
    lead: dict[str, Any], sources: list[dict[str, Any]]
) -> dict[str, Any]:
    """Minimal free-tier live path used when CrewAI is not installed."""
    from tasks import LEDGER_SCHEMA, normalize_writer_output

    key = get_secret("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY missing for live mode")
    system = (
        "You are LedgerMail's Writer. Write a personalized first-touch email of at "
        "most 140 words, no hype. Then emit a Claim Ledger JSON: one claim per "
        "sentence, each with a verbatim source span. Mark contradicted or inferred "
        "claims red, unsourced/stylistic claims amber, entailed claims green. "
        f"Return ONLY JSON shaped like this:\n{LEDGER_SCHEMA}"
    )
    user = json.dumps({"lead": lead, "sources": sources}, ensure_ascii=False)
    configured = groq_model()
    candidates = [configured]
    if configured != FALLBACK_GROQ_MODEL:
        candidates.append(FALLBACK_GROQ_MODEL)

    calls = 0
    data: dict[str, Any] | None = None
    used_model = configured
    payload: dict[str, Any] = {}
    for model in candidates:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "max_tokens": 2048,
            "reasoning_effort": "low",
        }
        try:
            calls += 1
            data = _post_groq(payload, key)
            used_model = model
            break
        except _ModelNotFound:
            continue
        except RuntimeError as exc:
            # Some deployments reject `reasoning_effort`; retry without it.
            if "HTTP 400" in str(exc):
                payload.pop("reasoning_effort", None)
                calls += 1
                data = _post_groq(payload, key)
                used_model = model
                break
            raise
    if data is None:
        raise RuntimeError("configured and fallback Groq models unavailable")

    content = _message_content(data)
    if not content:
        payload["max_tokens"] = 4096
        calls += 1
        data = _post_groq(payload, key)
        content = _message_content(data)
        if not content:
            raise RuntimeError("Groq returned empty content twice")

    ledger = normalize_writer_output(content)
    usage = data.get("usage") or {}
    tokens = int(usage.get("prompt_tokens", 0)) + int(usage.get("completion_tokens", 0))
    if not tokens:
        tokens = _estimate_tokens(lead, sources, system)
    return _finalize_live_ledger(
        ledger, lead, sources, calls, tokens, "direct-groq", used_model
    )


def _live_ledger(
    lead: dict[str, Any], sources: list[dict[str, Any]]
) -> dict[str, Any]:
    if str(get_secret("USE_CREWAI", "")).strip().lower() not in {"1", "true", "yes"}:
        return _direct_groq_ledger(lead, sources)
    try:
        from crewai import Crew, Process

        from agents import make_agents
        from tasks import build_tasks, normalize_writer_output
    except ImportError:
        return _direct_groq_ledger(lead, sources)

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
    return _finalize_live_ledger(
        ledger,
        lead,
        sources,
        len(tasks),
        _estimate_tokens(lead, sources, tasks),
        "crewai",
        groq_model(),
    )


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
    wants_live = not forced_fixture and (
        mode == "live"
        or (
            mode == "auto"
            and bool(get_secret("GROQ_API_KEY") or get_secret("GEMINI_API_KEY"))
        )
    )

    if not wants_live:
        return _fixture_ledger(payload, incoming, sources)

    try:
        return _live_ledger(task_lead, sources)
    except Exception as exc:  # never crash the demo
        return _fallback_ledger(payload, incoming, sources, exc)
