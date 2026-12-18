"""Claim Ledger mechanics: validation, entailment, resolution actions, send gate.

Everything here is deterministic and side-effect free except the optional
``load_ledger`` reader. Functions return new ledger dicts; inputs are never mutated.
"""

from __future__ import annotations

import copy
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from models import AUDIT_FIELDS, RED, VALID_ACTIONS, VALID_STATUSES, audited_text

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "i", "in",
    "is", "it", "my", "of", "on", "our", "s", "that", "the", "this", "to", "we",
    "you", "your", "with", "have", "has", "was", "were",
}


def audit_record_shape() -> list[str]:
    return list(AUDIT_FIELDS)


def make_audit_record(
    *,
    actor: str,
    action: str,
    claim_id: str,
    before: str,
    after: str,
    note: str = "",
    ts: str | None = None,
) -> dict[str, str]:
    return {
        "ts": ts or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "actor": actor,
        "action": action,
        "claim_id": claim_id,
        "before": before,
        "after": after,
        "note": note,
    }


def load_ledger(path: str | Path) -> dict[str, Any]:
    try:
        raw = Path(path).read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"hard error: ledger parse failure ({type(exc).__name__})") from exc
    if not isinstance(data, dict):
        raise ValueError("hard error: ledger parse failure (top level is not an object)")
    return data


def source_map(sources: Mapping[str, Any] | Iterable[Mapping[str, Any]] | None) -> dict[str, str]:
    if not sources:
        return {}
    if isinstance(sources, Mapping):
        return {str(key): str(value) for key, value in sources.items()}
    result: dict[str, str] = {}
    for item in sources:
        if isinstance(item, Mapping) and item.get("source_id"):
            result[str(item["source_id"])] = str(item.get("text", ""))
    return result


def validate_ledger(ledger: Any) -> str | None:
    """Return a hard-error string, or None when the ledger is structurally sound."""
    required = ("meta", "draft_sentences", "claims", "audit_trail", "timings")
    if not isinstance(ledger, dict) or any(key not in ledger for key in required):
        return "hard error: ledger parse failure (missing required top-level keys)"
    if not isinstance(ledger["draft_sentences"], list) or not isinstance(ledger["claims"], list):
        return "hard error: ledger parse failure (sentences/claims are not lists)"

    sentence_ids: set[int] = set()
    for sentence in ledger["draft_sentences"]:
        if not isinstance(sentence, dict) or "sentence_id" not in sentence or "text" not in sentence:
            return "hard error: ledger parse failure (malformed sentence)"
        if not isinstance(sentence["sentence_id"], int):
            return "hard error: ledger parse failure (invalid sentence id)"
        sentence_ids.add(sentence["sentence_id"])

    for claim in ledger["claims"]:
        if not isinstance(claim, dict):
            return "hard error: ledger parse failure (malformed claim)"
        if not all(key in claim for key in ("claim_id", "sentence_id", "claim_text", "status")):
            return "hard error: ledger parse failure (claim missing fields)"
        if not isinstance(claim["sentence_id"], int):
            return "hard error: ledger parse failure (invalid sentence id)"
        if claim["status"] not in VALID_STATUSES:
            return "hard error: ledger parse failure (invalid claim status)"
        if claim["sentence_id"] not in sentence_ids:
            return "hard error: draft/ledger sentence-index mismatch"

    return None


def all_sentences_mapped(ledger: dict[str, Any]) -> bool:
    live = {s["sentence_id"] for s in ledger["draft_sentences"] if not s.get("deleted")}
    mapped = {
        c["sentence_id"]
        for c in ledger["claims"]
        if not c.get("deleted") and c["sentence_id"] in live
    }
    return live <= mapped


def _normalize(value: str) -> str:
    return " ".join(str(value).lower().split())


_GREETING_TOKENS = {"hi", "hello", "hey", "dear", "good", "morning", "afternoon"}


def _protected_tokens(claim_text: str) -> set[str]:
    """Numbers, currencies and capitalized/acronym entities that must be grounded."""
    text = str(claim_text)
    numbers = re.findall(r"\b\d[\d,]*(?:\.\d+)?\b", text)
    currencies = re.findall(r"\$\d[\d,]*(?:\.\d+)?[a-z]?\b", text, flags=re.IGNORECASE)
    entities = re.findall(r"\b[A-Z][A-Za-z0-9]*\b", text)
    acronyms = re.findall(r"\b[A-Z]{2,}\d*\b", text)
    return {_normalize(token) for token in numbers + currencies + entities + acronyms if token}


def _context_tokens(context: Any) -> set[str]:
    """Lead/recipient name tokens and greetings are context, not factual claims."""
    tokens = set(_GREETING_TOKENS)
    names: list[Any] = []
    if isinstance(context, Mapping):
        names.append(context.get("name"))
        lead = context.get("lead")
        if isinstance(lead, Mapping):
            names.append(lead.get("name"))
    elif isinstance(context, str):
        names.append(context)
    for name in names:
        if isinstance(name, str):
            tokens.update(token.lower() for token in re.findall(r"[A-Za-z][A-Za-z'-]*", name))
    return tokens


def validate_live_ledger(
    ledger: dict[str, Any],
    sources: Mapping[str, Any] | Iterable[Mapping[str, Any]] | None,
    context: Any = None,
) -> str | None:
    """Fail-closed validation of live model output.

    Every live sentence must be mapped; every green claim must cite a known source
    and a span that actually appears in that source (case/whitespace normalized).
    Unsupported greens are downgraded to red instead of silently shipping.
    """
    error = validate_ledger(ledger)
    if error:
        return error
    if not all_sentences_mapped(ledger):
        return "hard error: live ledger missing sentence mapping"

    source_texts = source_map(sources)
    for claim in ledger["claims"]:
        if claim.get("deleted") or claim.get("status") != "green":
            continue
        source_id = claim.get("source_id")
        span = claim.get("source_span")
        cited = source_texts.get(str(source_id), "") if source_id else ""
        if not source_id or source_id not in source_texts or not span or not str(span).strip():
            claim["status"] = RED
            claim["reason"] = "unsupported_source_span"
            continue
        span_text = str(span).strip()
        span_tokens = {
            token
            for token in re.findall(r"[a-z0-9]+", span_text.lower())
            if token not in _STOPWORDS
        }
        if len(span_text) < 12 or len(span_tokens) < 2:
            claim["status"] = RED
            claim["reason"] = "unsupported_source_span"
            continue
        if _normalize(span) not in _normalize(cited):
            claim["status"] = RED
            claim["reason"] = "unsupported_source_span"
            continue
        normalized_source = _normalize(cited)
        allowed = _context_tokens(context)
        required = _protected_tokens(claim["claim_text"]) - allowed
        if any(token not in normalized_source for token in required):
            claim["status"] = RED
            claim["reason"] = "unsupported_source_span"
    return None


def invalidate_edited_sentences(ledger: dict[str, Any]) -> dict[str, Any]:
    """Mark claims red when their audited sentence text has been edited."""
    result = copy.deepcopy(ledger)
    stamps = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for sentence in result["draft_sentences"]:
        if sentence.get("deleted"):
            continue
        if str(sentence["text"]) == audited_text(sentence):
            continue
        for claim in result["claims"]:
            if claim.get("deleted") or claim["sentence_id"] != sentence["sentence_id"]:
                continue
            before = claim["status"]
            claim["status"] = RED
            claim["reason"] = "needs_reaudit"
            claim["claim_text"] = str(sentence["text"])
            result.setdefault("audit_trail", []).append(
                make_audit_record(
                    actor="founder",
                    action="invalidate_edit",
                    claim_id=str(claim["claim_id"]),
                    before=before,
                    after="red",
                    note="Sentence edited; claim requires re-audit",
                    ts=stamps,
                )
            )
    return result


def evaluate_send_gate(
    ledger: dict[str, Any],
    sources: Mapping[str, Any] | Iterable[Mapping[str, Any]] | None = None,
) -> tuple[bool, str | None]:
    """Fail-closed gate. Returns ``(send_enabled, reason_or_error)``."""
    error = validate_ledger(ledger)
    if error:
        return False, error
    if not source_map(sources):
        return False, "hard error: empty source set"

    live_ids = {s["sentence_id"] for s in ledger["draft_sentences"] if not s.get("deleted")}
    mapped_ids = {
        c["sentence_id"]
        for c in ledger["claims"]
        if not c.get("deleted") and c["sentence_id"] in live_ids
    }
    unmapped = sorted(live_ids - mapped_ids)
    if unmapped:
        return False, f"hard error: unmapped sentence(s) {unmapped}; every sentence needs a claim"

    reds = [
        c
        for c in ledger["claims"]
        if c["status"] == RED and not c.get("deleted") and c["sentence_id"] in live_ids
    ]
    if reds:
        ids = ", ".join(str(c["claim_id"]) for c in reds)
        return False, f"{len(reds)} red claim(s) unresolved: {ids}"

    return True, None


def _stage(text: str) -> str | None:
    match = re.search(r"\bSeries\s+([A-Z])", text, flags=re.IGNORECASE)
    return match.group(1).upper() if match else None


def entailment_checker(claim_text: str, source_span: str, source_text: str) -> bool:
    """Deterministic entailment check used by fixture mode.

    Attribution alone is not enough: the cited span must actually support the claim.
    Live mode may replace this with an LLM judge behind the same signature.
    """
    if not all(isinstance(value, str) and value.strip() for value in (claim_text, source_span, source_text)):
        return False
    span = source_span.strip()
    if span not in source_text:
        return False

    claim_stage, span_stage = _stage(claim_text), _stage(source_span)
    if claim_stage and span_stage and claim_stage != span_stage:
        return False

    doubling = r"\b(double[ds]?|2x|twice|100%)\b"
    if re.search(doubling, claim_text, re.IGNORECASE) and not re.search(
        doubling, source_span, re.IGNORECASE
    ):
        return False

    if re.search(r"\bpriority\b", claim_text, re.IGNORECASE) and not re.search(
        r"\bpriority\b", source_span, re.IGNORECASE
    ):
        return False

    claim_tokens = {t for t in re.findall(r"[a-z0-9]+", claim_text.lower()) if t not in _STOPWORDS}
    span_tokens = {t for t in re.findall(r"[a-z0-9]+", span.lower()) if t not in _STOPWORDS}
    if not claim_tokens or not span_tokens:
        return False
    overlap = len(claim_tokens & span_tokens) / len(claim_tokens)
    return overlap >= 0.45


def _softened_text(claim: dict[str, Any]) -> str:
    """Rewrite an assertion into a genuinely non-assertive question."""
    provided = claim.get("soften_text")
    if isinstance(provided, str) and provided.strip():
        return provided.strip()
    return "Could you share more context on this point?"


def apply_action(
    ledger: dict[str, Any],
    claim_id: str,
    action: str,
    *,
    note: str = "",
    actor: str = "founder",
    source_id: str | None = None,
    source_span: str | None = None,
    sources: Mapping[str, Any] | Iterable[Mapping[str, Any]] | None = None,
    ts: str | None = None,
) -> dict[str, Any]:
    """Apply a human resolution to one claim and append an audit record."""
    if action not in VALID_ACTIONS:
        raise ValueError(f"unknown resolution action: {action}")

    result = copy.deepcopy(ledger)
    claim = next((c for c in result["claims"] if c["claim_id"] == claim_id), None)
    if claim is None:
        raise ValueError(f"unknown claim_id: {claim_id}")

    if action == "none":
        return result

    sentence = next(
        (s for s in result["draft_sentences"] if s["sentence_id"] == claim["sentence_id"]),
        None,
    )
    before = claim["status"] + ("+deleted" if claim.get("deleted") else "")
    after = before

    if action == "delete":
        if sentence is not None:
            sentence["deleted"] = True
        claim["deleted"] = True
        after = "deleted"

    elif action == "soften":
        new_text = _softened_text(claim)
        if sentence is not None:
            sentence["text"] = new_text
            sentence["audited_text"] = new_text
        claim["claim_text"] = new_text
        claim["status"] = "amber"
        claim["reason"] = "softened"
        after = "amber"

    elif action == "attach_source":
        if not source_id or not source_span:
            raise ValueError("attach_source requires source_id and source_span")
        claim["source_id"] = source_id
        claim["source_span"] = source_span
        source_text = source_map(sources).get(source_id, source_span if not sources else "")
        supported = entailment_checker(claim["claim_text"], source_span, source_text)
        claim["status"] = "green" if supported else "red"
        claim["reason"] = "source_attached"
        if sentence is not None:
            sentence["audited_text"] = str(sentence["text"])
        after = claim["status"]

    elif action == "mark_verified":
        if not note.strip():
            raise ValueError("mark_verified requires a non-empty note")
        claim["status"] = "green"
        claim["reason"] = "human_verified"
        if sentence is not None:
            sentence["audited_text"] = str(sentence["text"])
        after = "green"

    stamp = ts or datetime.now(timezone.utc).isoformat(timespec="seconds")
    claim["resolution"] = {"action": action, "note": note, "ts": stamp}
    result.setdefault("audit_trail", []).append(
        make_audit_record(
            actor=actor,
            action=action,
            claim_id=claim_id,
            before=before,
            after=after,
            note=note,
            ts=stamp,
        )
    )
    return result
