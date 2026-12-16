"""Tests for the fail-closed Claim Ledger send gate.

These are written before the implementation (TDD red phase).
"""

import copy
import json
import tempfile
from pathlib import Path

import pytest

from claim_ledger import apply_action, evaluate_send_gate, load_ledger


SOURCES = {
    "site_scrape": (
        "Northstar Security helps fintech teams automate compliance evidence. "
        "We raised a Series A led by Acme Ventures in 2024. "
        "Our platform processes 12,000 evidence items per month."
    ),
    "linkedin_profile": (
        "We are hiring across engineering, product, and customer success. "
        "Open roles: 14. See our benefits and culture page."
    ),
    "crm_notes": (
        "Maya submitted a demo request. She said: 'We're drowning in SOC2 evidence "
        "collection. I need a clean story before the Q3 board update.'"
    ),
}


def base_ledger():
    return {
        "meta": {"lead_id": "lead-001", "generated_at": "2026-01-01T00:00:00Z", "mode": "fixture"},
        "draft_sentences": [
            {"sentence_id": 0, "text": "Hi Maya — your note caught my eye.", "deleted": False},
            {
                "sentence_id": 1,
                "text": "Congrats on the Series B — a big milestone.",
                "deleted": False,
            },
        ],
        "claims": [
            {
                "claim_id": "c1",
                "sentence_id": 0,
                "claim_text": "Maya reached out with a note",
                "source_id": "crm_notes",
                "source_span": "Maya submitted a demo request.",
                "status": "green",
                "reason": "entailed",
                "resolution": None,
            },
            {
                "claim_id": "c2",
                "sentence_id": 1,
                "claim_text": "Northstar raised a Series B",
                "source_id": "site_scrape",
                "source_span": "We raised a Series A led by Acme Ventures in 2024.",
                "status": "red",
                "reason": "contradicted",
                "resolution": None,
            },
        ],
        "audit_trail": [],
        "timings": {"manual_minutes": 22, "agent_seconds": 160, "review_seconds": 90},
    }


def test_gate_disabled_when_any_red_claim_exists():
    enabled, error = evaluate_send_gate(base_ledger(), SOURCES)
    assert enabled is False
    assert "red" in (error or "")


def test_gate_enabled_when_no_red_and_amber_allowed():
    ledger = base_ledger()
    ledger["claims"][1].update(
        {"status": "amber", "reason": "softened", "source_id": None, "source_span": None}
    )
    enabled, error = evaluate_send_gate(ledger, SOURCES)
    assert enabled is True
    assert error is None


def test_gate_disabled_on_parse_failure():
    enabled, error = evaluate_send_gate({"draft_sentences": [], "claims": []}, SOURCES)
    assert enabled is False
    assert "parse" in (error or "")


def test_gate_disabled_on_empty_source_set():
    enabled, error = evaluate_send_gate(base_ledger(), {})
    assert enabled is False
    assert "source" in (error or "")


def test_gate_disabled_on_sentence_index_mismatch():
    ledger = base_ledger()
    ledger["claims"][0]["sentence_id"] = 99
    enabled, error = evaluate_send_gate(ledger, SOURCES)
    assert enabled is False
    assert "mismatch" in (error or "")


def test_gate_disabled_when_sentence_has_no_claim():
    ledger = base_ledger()
    ledger["claims"] = [ledger["claims"][1]]
    enabled, error = evaluate_send_gate(ledger, SOURCES)
    assert enabled is False
    assert "unmapped" in (error or "")


def test_delete_removes_claim_from_blocking_count():
    ledger = apply_action(base_ledger(), "c2", "delete", actor="founder")
    enabled, error = evaluate_send_gate(ledger, SOURCES)
    assert enabled is True
    assert error is None
    assert ledger["claims"][1]["deleted"] is True
    assert ledger["draft_sentences"][1]["deleted"] is True


def test_load_ledger_rejects_invalid_json(tmp_path: Path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_ledger(bad)


def test_load_ledger_accepts_valid_json(tmp_path: Path):
    good = tmp_path / "good.json"
    good.write_text(json.dumps(base_ledger()), encoding="utf-8")
    assert load_ledger(good)["meta"]["lead_id"] == "lead-001"


def test_evaluate_send_gate_never_mutates_input():
    ledger = base_ledger()
    snapshot = copy.deepcopy(ledger)
    evaluate_send_gate(ledger, SOURCES)
    assert ledger == snapshot
