"""Integrity tests for edit invalidation, softened rewrites and live validation."""

from __future__ import annotations

import copy

import run_agent
from claim_ledger import apply_action, evaluate_send_gate, invalidate_edited_sentences, validate_live_ledger
from models import audited_text, label_for_claim


def base_ledger():
    return {
        "meta": {"lead_id": "lead-001", "mode": "fixture"},
        "draft_sentences": [
            {
                "sentence_id": 0,
                "text": "Northstar raised a Series B.",
                "audited_text": "Northstar raised a Series B.",
                "deleted": False,
            }
        ],
        "claims": [
            {
                "claim_id": "c2",
                "sentence_id": 0,
                "label": "Series B milestone",
                "claim_text": "Northstar raised a Series B",
                "soften_text": "Can you confirm whether Northstar recently raised a Series B?",
                "source_id": "site_scrape",
                "source_span": "We raised a Series A led by Acme Ventures in 2024.",
                "status": "green",
                "reason": "entailed",
                "resolution": None,
                "deleted": False,
            }
        ],
        "audit_trail": [],
        "timings": {"manual_minutes": 22, "agent_seconds": 160, "review_seconds": 90},
    }


SOURCES = [
    {
        "source_id": "site_scrape",
        "source_type": "site_scrape",
        "title": "Website",
        "url": "https://northstar.example/about",
        "text": "Northstar Security helps fintech teams automate compliance evidence. We raised a Series A led by Acme Ventures in 2024.",
    }
]


def test_edit_invalidation_locks_send():
    ledger = base_ledger()
    ledger["draft_sentences"][0]["text"] = "Northstar raised a Series C."
    invalidated = invalidate_edited_sentences(ledger)
    claim = invalidated["claims"][0]
    assert claim["status"] == "red"
    assert claim["reason"] == "needs_reaudit"
    assert claim["claim_text"] == "Northstar raised a Series C."
    assert evaluate_send_gate(invalidated, SOURCES)[0] is False


def test_mark_verified_after_edit_unlocks_and_updates_audited_text():
    ledger = base_ledger()
    ledger["draft_sentences"][0]["text"] = "Northstar raised a Series C."
    invalidated = invalidate_edited_sentences(ledger)
    resolved = apply_action(invalidated, "c2", "mark_verified", note="confirmed on call")
    sentence = resolved["draft_sentences"][0]
    assert sentence["audited_text"] == sentence["text"]
    assert resolved["claims"][0]["status"] == "green"
    assert evaluate_send_gate(resolved, SOURCES)[0] is True


def test_soften_rewrites_assertion_and_persists():
    resolved = apply_action(base_ledger(), "c2", "soften")
    text = "Can you confirm whether Northstar recently raised a Series B?"
    assert resolved["draft_sentences"][0]["text"] == text
    assert resolved["draft_sentences"][0]["audited_text"] == text
    assert resolved["claims"][0]["claim_text"] == text
    assert resolved["claims"][0]["status"] == "amber"
    assert resolved["claims"][0]["reason"] == "softened"


def test_soften_without_fixture_text_is_non_assertive():
    ledger = base_ledger()
    ledger["claims"][0].pop("soften_text")
    resolved = apply_action(ledger, "c2", "soften")
    text = resolved["draft_sentences"][0]["text"]
    assert text == "Could you share more context on this point?"
    assert text.endswith("?")


def test_live_green_invented_span_is_downgraded_and_blocks():
    ledger = base_ledger()
    ledger["claims"][0]["status"] = "green"
    ledger["claims"][0]["source_span"] = "invented span that does not exist"
    assert validate_live_ledger(ledger, SOURCES) is None
    assert ledger["claims"][0]["status"] == "red"
    assert ledger["claims"][0]["reason"] == "unsupported_source_span"
    assert evaluate_send_gate(ledger, SOURCES)[0] is False


def test_live_real_span_stays_green():
    ledger = base_ledger()
    ledger["claims"][0]["status"] = "green"
    ledger["claims"][0]["source_span"] = "We raised a Series A led by Acme Ventures in 2024."
    assert validate_live_ledger(ledger, SOURCES) is None
    assert ledger["claims"][0]["status"] == "green"
    assert evaluate_send_gate(ledger, SOURCES)[0] is True


def test_lead_name_and_greeting_are_exempt_from_protected_tokens():
    website = [
        {
            "source_id": "site_scrape",
            "source_type": "site_scrape",
            "title": "Website",
            "url": "https://northstar.example/about",
            "text": "Our platform handles SOC2 evidence collection for fintech teams.",
        }
    ]
    ledger = base_ledger()
    ledger["claims"][0]["status"] = "green"
    ledger["claims"][0]["claim_text"] = (
        "Hi Maya — your note about drowning in SOC2 evidence collection caught my eye."
    )
    ledger["claims"][0]["source_span"] = "SOC2 evidence collection"
    assert validate_live_ledger(ledger, website, {"name": "Maya Chen"}) is None
    assert ledger["claims"][0]["status"] == "green"


def test_live_series_z_citing_series_a_is_red():
    ledger = base_ledger()
    ledger["claims"][0]["status"] = "green"
    ledger["claims"][0]["claim_text"] = "Northstar raised a Series Z"
    ledger["claims"][0]["source_span"] = "We raised a Series A led by Acme Ventures in 2024."
    assert validate_live_ledger(ledger, SOURCES) is None
    assert ledger["claims"][0]["status"] == "red"
    assert ledger["claims"][0]["reason"] == "unsupported_source_span"


def test_live_tiny_span_is_red():
    ledger = base_ledger()
    ledger["claims"][0]["status"] = "green"
    ledger["claims"][0]["source_span"] = "a"
    assert validate_live_ledger(ledger, SOURCES) is None
    assert ledger["claims"][0]["status"] == "red"


def test_live_unprotected_number_is_red():
    careers = [
        {
            "source_id": "linkedin_profile",
            "source_type": "careers_page",
            "title": "Careers",
            "url": "https://northstar.example/careers",
            "text": "We are hiring across engineering, product, and customer success. Open roles: 14.",
        }
    ]
    ledger = base_ledger()
    ledger["claims"][0]["status"] = "green"
    ledger["claims"][0]["claim_text"] = "Northstar added 500 new hires"
    ledger["claims"][0]["source_id"] = "linkedin_profile"
    ledger["claims"][0]["source_span"] = "We are hiring across engineering, product, and customer success."
    assert validate_live_ledger(ledger, careers) is None
    assert ledger["claims"][0]["status"] == "red"


def test_live_valid_fixture_spans_stay_green():
    from run_agent import load_fixture_payload

    payload = load_fixture_payload()
    ledger = {
        "meta": {},
        "draft_sentences": payload["draft_sentences"],
        "claims": [],
        "audit_trail": [],
        "timings": payload["timings"],
    }
    ledger["claims"] = copy.deepcopy(payload["claims"])
    assert validate_live_ledger(ledger, payload["sources"]) is None
    assert all(
        claim["status"] == "green"
        for claim in ledger["claims"]
        if claim["claim_id"] in {"c1", "c3", "c6"}
    )


def test_soften_fallback_is_natural_question():
    ledger = base_ledger()
    ledger["claims"][0].pop("soften_text")
    resolved = apply_action(ledger, "c2", "soften")
    assert resolved["draft_sentences"][0]["text"] == "Could you share more context on this point?"


def test_live_missing_mapping_is_hard_error():
    ledger = base_ledger()
    ledger["claims"][0]["sentence_id"] = 9
    error = validate_live_ledger(ledger, SOURCES)
    assert error and "hard error" in error


def test_direct_adapter_is_default_even_when_crewai_importable(monkeypatch):
    monkeypatch.delenv("USE_CREWAI", raising=False)
    marker = {"meta": {"mode": "direct-marker"}}
    monkeypatch.setattr(run_agent, "_direct_groq_ledger", lambda lead, sources: marker)
    assert run_agent._live_ledger({}, []) is marker


def test_labels_come_from_payload_or_claim_text():
    assert label_for_claim({"label": "Series B milestone", "claim_text": "x"}) == "Series B milestone"
    assert label_for_claim({"claim_text": "Northstar raised a Series B"}) == "Northstar raised a Series B"
