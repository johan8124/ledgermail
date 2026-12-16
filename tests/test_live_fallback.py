"""Fallback behavior tests using fake LLM/API failures — no live key required."""

from __future__ import annotations

import json

import pytest

import run_agent
from claim_ledger import audit_record_shape, evaluate_send_gate
from run_agent import run_pipeline
from tasks import normalize_writer_output


def _raise(message: str):
    def fake_live(lead, sources):
        raise RuntimeError(message)

    return fake_live


def test_api_error_falls_back_with_banner_and_audit(monkeypatch):
    monkeypatch.setattr("run_agent._live_ledger", _raise("API 429 rate limit"))
    ledger = run_pipeline({}, "live")

    assert ledger["meta"]["mode"] == "fixture"
    assert "RuntimeError" in ledger["meta"]["banner"]
    assert "API 429" in ledger["meta"]["banner"]
    assert ledger["meta"]["fallback_events"][0]["error_class"] == "RuntimeError"
    assert len(ledger["audit_trail"]) == 1
    assert set(ledger["audit_trail"][0]) == set(audit_record_shape())
    assert ledger["audit_trail"][0]["action"] == "fallback"


def test_malformed_json_falls_back_with_banner(monkeypatch):
    def fake_live(lead, sources):
        raise ValueError("hard error: malformed LLM JSON (Expecting value)")

    monkeypatch.setattr("run_agent._live_ledger", fake_live)
    ledger = run_pipeline({}, "live")

    assert ledger["meta"]["mode"] == "fixture"
    assert "malformed LLM JSON" in ledger["meta"]["banner"]
    assert ledger["meta"]["fallback_events"][0]["error_class"] == "ValueError"


def test_normalize_writer_output_rejects_malformed_json():
    with pytest.raises(ValueError, match="malformed LLM JSON"):
        normalize_writer_output("{not json")


def test_missing_sentence_mapping_rejects_writer_output():
    bad = {
        "draft_sentences": [{"sentence_id": 0, "text": "Hello.", "deleted": False}],
        "claims": [
            {
                "claim_id": "c1",
                "sentence_id": 9,
                "claim_text": "unmapped claim",
                "source_id": None,
                "source_span": None,
                "status": "red",
                "reason": "unsourced",
            }
        ],
    }
    with pytest.raises(ValueError, match="sentence-index mismatch"):
        normalize_writer_output(json.dumps(bad))


def test_index_mismatch_disables_send_with_hard_error():
    ledger = {
        "meta": {"mode": "live"},
        "draft_sentences": [{"sentence_id": 0, "text": "Hello.", "deleted": False}],
        "claims": [
            {
                "claim_id": "c1",
                "sentence_id": 9,
                "claim_text": "unmapped claim",
                "status": "red",
            }
        ],
        "audit_trail": [],
        "timings": {},
    }
    enabled, error = evaluate_send_gate(ledger, [{"source_id": "s", "text": "evidence"}])
    assert enabled is False
    assert "hard error" in error
    assert "mismatch" in error


def test_both_groq_models_unavailable_falls_back(monkeypatch):
    def boom(payload, key):
        raise run_agent._ModelNotFound(payload["model"])

    monkeypatch.setattr("run_agent._post_groq", boom)
    ledger = run_pipeline(run_agent.load_fixture_payload()["lead"], "live")
    assert ledger["meta"]["mode"] == "fixture"
    assert ledger["meta"]["banner"]
    assert ledger["audit_trail"][0]["action"] == "fallback"


def test_reasoning_field_is_never_used_as_draft():
    data = {"choices": [{"message": {"reasoning": "Series B draft", "content": "final"}}]}
    assert run_agent._message_content(data) == "final"


def test_fixture_mode_never_calls_live(monkeypatch):
    def forbidden(lead, sources):
        raise AssertionError("live path must not be called in fixture mode")

    monkeypatch.setattr("run_agent._live_ledger", forbidden)
    monkeypatch.setenv("GROQ_API_KEY", "test-placeholder")
    ledger = run_pipeline({}, "fixture")
    assert ledger["meta"]["mode"] == "fixture"
    assert ledger["audit_trail"] == []
