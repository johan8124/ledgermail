"""CrewAI tasks for the live pipeline, including Claim Ledger JSON production."""

from __future__ import annotations

import json
import re
from typing import Any

LEDGER_SCHEMA = """{
  "draft_sentences": [{"sentence_id": 0, "text": "...", "deleted": false}],
  "claims": [{
    "claim_id": "c1", "sentence_id": 0, "claim_text": "...",
    "source_id": "site_scrape|linkedin_profile|crm_notes|null",
    "source_span": "verbatim span|null",
    "status": "green|amber|red",
    "reason": "entailed|unsourced|inferred|contradicted|softened|source_attached|human_verified",
    "resolution": null
  }]
}"""


def _task(agent: Any, description: str, expected_output: str) -> Any:
    from crewai import Task

    return Task(description=description, expected_output=expected_output, agent=agent)


def build_tasks(agents: dict[str, Any], lead: dict[str, Any], sources: list[dict[str, Any]]) -> list[Any]:
    source_text = "\n\n".join(
        f"[{s.get('source_id')}] {s.get('title', '')}: {s.get('text', '')}" for s in sources
    )
    lead_text = json.dumps(lead, ensure_ascii=False)

    research = _task(
        agents["researcher"],
        description=(
            "Read the lead record and the source snippets below. Produce a short enrichment "
            "brief with exact quoted spans. Do not scrape the web. Do not infer growth, funding "
            "stage, or priorities unless a source states them verbatim.\n\n"
            f"LEAD: {lead_text}\n\nSOURCES:\n{source_text}"
        ),
        expected_output="A bullet list of verified facts, each followed by its verbatim source span.",
    )
    score = _task(
        agents["scorer"],
        description=(
            "Using only the researcher brief, score lead fit from 0 to 100 and give three "
            "reasons, each with a quoted span. If evidence is thin, lower the score."
        ),
        expected_output="A JSON object: {\"score\": int, \"reasons\": [string, string, string]}.",
    )
    write = _task(
        agents["writer"],
        description=(
            "Write a personalized first-touch email of at most 140 words, no hype, plain voice. "
            "Then build a Claim Ledger: one claim per sentence, each mapped to a source_id and a "
            "verbatim source_span when supported. Mark a claim red when a cited source "
            "contradicts it or when it is an inference; mark amber when it is stylistic or "
            "unsourced; mark green only when the span actually entails the claim.\n"
            f"Return ONLY JSON shaped like this:\n{LEDGER_SCHEMA}\n\nLEAD: {lead_text}"
        ),
        expected_output="A single JSON object with draft_sentences and claims arrays. No prose.",
    )
    return [research, score, write]


def normalize_writer_output(raw: Any) -> dict[str, Any]:
    """Parse and minimally validate the Writer task output into a ledger skeleton."""
    if raw is None:
        raise ValueError("hard error: empty writer output")
    text = str(getattr(raw, "raw", raw)).strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"hard error: malformed LLM JSON ({exc.msg})") from exc

    sentences = payload.get("draft_sentences")
    claims = payload.get("claims")
    if not isinstance(sentences, list) or not isinstance(claims, list):
        raise ValueError("hard error: malformed LLM JSON (missing draft_sentences/claims)")
    if not sentences:
        raise ValueError("hard error: malformed LLM JSON (empty draft)")

    sentence_ids = {s.get("sentence_id") for s in sentences if isinstance(s, dict)}
    for claim in claims:
        if not isinstance(claim, dict) or claim.get("sentence_id") not in sentence_ids:
            raise ValueError("hard error: draft/ledger sentence-index mismatch")

    return {
        "meta": {},
        "draft_sentences": sentences,
        "claims": claims,
        "audit_trail": [],
        "timings": {"manual_minutes": 22, "agent_seconds": 160, "review_seconds": 90},
    }
