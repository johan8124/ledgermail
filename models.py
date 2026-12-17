"""Canonical data shapes for the LedgerMail Claim Ledger.

Standard library only so that fixture replay works before CrewAI is installed.
"""

from __future__ import annotations

from typing import Any, Literal, TypedDict

GREEN: Literal["green"] = "green"
AMBER: Literal["amber"] = "amber"
RED: Literal["red"] = "red"

VALID_STATUSES = (GREEN, AMBER, RED)
VALID_ACTIONS = ("none", "delete", "soften", "attach_source", "mark_verified")
VALID_REASONS = (
    "entailed",
    "unsourced",
    "inferred",
    "contradicted",
    "softened",
    "source_attached",
    "human_verified",
    "needs_reaudit",
    "unsupported_source_span",
)

AUDIT_FIELDS = ("ts", "actor", "action", "claim_id", "before", "after", "note")


class DraftSentence(TypedDict):
    sentence_id: int
    text: str
    deleted: bool
    audited_text: str


class Claim(TypedDict, total=False):
    claim_id: str
    sentence_id: int
    claim_text: str
    label: str
    soften_text: str | None
    source_id: str | None
    source_span: str | None
    status: str
    reason: str
    resolution: dict[str, Any] | None
    deleted: bool


class Ledger(TypedDict):
    meta: dict[str, Any]
    draft_sentences: list[DraftSentence]
    claims: list[Claim]
    audit_trail: list[dict[str, Any]]
    timings: dict[str, int]


def new_draft_sentence(sentence_id: int, text: str, deleted: bool = False) -> DraftSentence:
    return {
        "sentence_id": sentence_id,
        "text": text,
        "deleted": deleted,
        "audited_text": text,
    }


def new_claim(
    claim_id: str,
    sentence_id: int,
    claim_text: str,
    source_id: str | None,
    source_span: str | None,
    status: str,
    reason: str,
    resolution: dict[str, Any] | None = None,
    deleted: bool = False,
) -> Claim:
    return {
        "claim_id": claim_id,
        "sentence_id": sentence_id,
        "claim_text": claim_text,
        "source_id": source_id,
        "source_span": source_span,
        "status": status,
        "reason": reason,
        "resolution": resolution,
        "deleted": deleted,
    }


def new_ledger(
    lead_id: str,
    mode: str,
    draft_sentences: list[DraftSentence],
    claims: list[Claim],
    timings: dict[str, int] | None = None,
) -> Ledger:
    return {
        "meta": {
            "lead_id": lead_id,
            "generated_at": "2026-01-01T00:00:00Z",
            "mode": mode,
        },
        "draft_sentences": draft_sentences,
        "claims": claims,
        "audit_trail": [],
        "timings": timings
        or {"manual_minutes": 22, "agent_seconds": 160, "review_seconds": 90},
    }


def word_count(ledger: dict[str, Any]) -> int:
    return sum(
        len(sentence["text"].split())
        for sentence in ledger.get("draft_sentences", [])
        if not sentence.get("deleted")
    )


def count_by_status(ledger: dict[str, Any]) -> dict[str, int]:
    counts = {GREEN: 0, AMBER: 0, RED: 0}
    for claim in ledger.get("claims", []):
        if claim.get("deleted"):
            continue
        if claim.get("status") in counts:
            counts[claim["status"]] += 1
    return counts


def draft_text(ledger: dict[str, Any]) -> str:
    return "\n".join(
        sentence["text"]
        for sentence in sorted(
            ledger.get("draft_sentences", []), key=lambda s: s["sentence_id"]
        )
        if not sentence.get("deleted")
    )


def audited_text(sentence: dict[str, Any]) -> str:
    """Return the last text a human or the agent actually audited."""
    value = sentence.get("audited_text")
    return str(sentence["text"] if value is None else value)


def label_for_claim(claim: dict[str, Any]) -> str:
    """Human-readable claim label; derives one for live/unknown claims."""
    label = claim.get("label")
    if isinstance(label, str) and label.strip():
        return label.strip()
    text = str(claim.get("claim_text", "")).strip().rstrip(" .!?")
    words = text.split()[:6]
    return " ".join(words) if words else "Claim"
