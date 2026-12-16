"""Tests for Claim Ledger resolution actions, audit trail and entailment.

Written before the implementation (TDD red phase).
"""

import copy

import pytest

from claim_ledger import (
    apply_action,
    audit_record_shape,
    entailment_checker,
    make_audit_record,
)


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
                "claim_text": "Maya is drowning in SOC2 evidence collection",
                "source_id": "crm_notes",
                "source_span": "We're drowning in SOC2 evidence collection.",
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


def test_delete_transition():
    ledger = apply_action(base_ledger(), "c2", "delete", actor="founder")
    claim = ledger["claims"][1]
    assert claim["deleted"] is True
    assert claim["status"] == "red"
    assert claim["resolution"]["action"] == "delete"
    assert ledger["draft_sentences"][1]["deleted"] is True


def test_soften_transition():
    ledger = apply_action(base_ledger(), "c2", "soften", note="softened to a question")
    claim = ledger["claims"][1]
    assert claim["status"] == "amber"
    assert claim["reason"] == "softened"
    assert "?" in ledger["draft_sentences"][1]["text"]


def test_attach_source_entailed_turns_green():
    ledger = base_ledger()
    ledger["claims"][0].update({"status": "red", "reason": "inferred"})
    result = apply_action(
        ledger,
        "c1",
        "attach_source",
        source_id="crm_notes",
        source_span="We're drowning in SOC2 evidence collection.",
    )
    claim = result["claims"][0]
    assert claim["status"] == "green"
    assert claim["reason"] == "source_attached"
    assert claim["source_id"] == "crm_notes"


def test_attach_source_unknown_source_id_fails_closed():
    result = apply_action(
        base_ledger(),
        "c1",
        "attach_source",
        source_id="BOGUS_SOURCE",
        source_span="anything at all",
        sources=SOURCES,
    )
    claim = result["claims"][0]
    assert claim["status"] == "red"
    assert claim["reason"] == "source_attached"


def test_attach_source_unsupported_span_stays_red():
    result = apply_action(
        base_ledger(),
        "c2",
        "attach_source",
        source_id="site_scrape",
        source_span="We raised a Series A led by Acme Ventures in 2024.",
    )
    claim = result["claims"][1]
    assert claim["status"] == "red"
    assert claim["reason"] == "source_attached"


def test_mark_verified_requires_note():
    with pytest.raises(ValueError):
        apply_action(base_ledger(), "c2", "mark_verified", note="")


def test_mark_verified_transition():
    result = apply_action(
        base_ledger(), "c2", "mark_verified", note="Confirmed with Maya on the call."
    )
    claim = result["claims"][1]
    assert claim["status"] == "green"
    assert claim["reason"] == "human_verified"
    assert claim["resolution"]["note"] == "Confirmed with Maya on the call."


def test_unknown_action_is_rejected():
    with pytest.raises(ValueError):
        apply_action(base_ledger(), "c2", "explode")


def test_audit_record_shape_and_appended_entries():
    record = make_audit_record(
        actor="founder", action="delete", claim_id="c2", before="red", after="deleted", note="x"
    )
    assert set(record.keys()) == set(audit_record_shape())
    assert record["actor"] == "founder"
    assert record["ts"]

    ledger = apply_action(base_ledger(), "c2", "delete", note="wrong funding stage")
    assert len(ledger["audit_trail"]) == 1
    assert ledger["audit_trail"][0]["action"] == "delete"
    assert ledger["audit_trail"][0]["claim_id"] == "c2"


def test_entailment_checker_false_for_unsupported_span():
    assert (
        entailment_checker(
            "Northstar raised a Series B",
            "We raised a Series A led by Acme Ventures in 2024.",
            SOURCES["site_scrape"],
        )
        is False
    )


def test_entailment_checker_true_for_supported_span():
    assert (
        entailment_checker(
            "Maya is drowning in SOC2 evidence collection",
            "We're drowning in SOC2 evidence collection.",
            SOURCES["crm_notes"],
        )
        is True
    )


def test_entailment_checker_false_for_missing_span():
    assert entailment_checker("anything", "not present in source", SOURCES["site_scrape"]) is False


def test_actions_do_not_mutate_input():
    original = base_ledger()
    snapshot = copy.deepcopy(original)
    apply_action(original, "c2", "delete")
    assert original == snapshot
