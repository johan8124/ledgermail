"""App-level behavior for the LedgerMail audit workspace."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from claim_ledger import apply_action

APP = Path(__file__).resolve().parent.parent / "app.py"


def _run():
    return AppTest.from_file(APP, default_timeout=60).run()


def _pipeline(at):
    return next(selectbox for selectbox in at.selectbox if selectbox.label == "Pipeline")


def test_first_load_is_demo_even_with_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "placeholder-not-a-real-key")
    at = _run()

    assert len(at.exception) == 0
    assert at.session_state["ledger"]["meta"]["mode"] == "fixture"
    assert _pipeline(at).value == "Demo workspace (Northstar)"


def test_demo_mode_forces_fixture(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "fixture")
    monkeypatch.setenv("GROQ_API_KEY", "placeholder-not-a-real-key")
    at = _run()

    assert at.session_state["ledger"]["meta"]["mode"] == "fixture"
    assert _pipeline(at).disabled is True


def test_live_option_is_still_selectable():
    at = _run()
    options = _pipeline(at).options

    assert "Demo workspace (Northstar)" in options
    assert "Auto (live if key)" in options
    live = next(option for option in options if option.startswith("Live analysis — Groq"))

    _pipeline(at).set_value(live)
    at = at.run()
    assert _pipeline(at).value == live


def test_unsaved_draft_edits_refuse_apply():
    at = _run()
    draft_key = next(key for key in at.session_state.keys() if key.startswith("draft_0_"))
    at.session_state[draft_key] = "Edited but not saved."
    at = at.run()
    selectbox = next(box for box in at.selectbox if box.key == "act_1")
    selectbox.set_value("Delete sentence")
    at = at.run()
    apply = next(button for button in at.button if button.label == "Apply claim actions")
    at = apply.click().run()

    assert any("Unsaved draft edits" in item.value for item in at.error)
    assert at.session_state["ledger"]["claims"][1].get("deleted", False) is False


def test_edit_save_locks_then_mark_verified_unlocks():
    unlocked = apply_action(at_ledger(), "c2", "delete", note="source says Series A")
    unlocked = apply_action(unlocked, "c4", "soften")
    at = _run()
    at.session_state["ledger"] = unlocked
    for sentence in unlocked["draft_sentences"]:
        prefix = f"draft_{sentence['sentence_id']}_"
        key = next(key for key in at.session_state.keys() if key.startswith(prefix))
        at.session_state[key] = sentence.get("audited_text", sentence["text"])
    at = at.run()
    draft_key = next(key for key in at.session_state.keys() if key.startswith("draft_0_"))
    at.session_state[draft_key] = "A changed opening line that was never audited."
    at = at.run()

    new_text = "A changed opening line that was never audited."
    save = next(button for button in at.button if button.label == "Save draft edits")
    at = save.click().run()
    assert at.session_state[draft_key] == new_text
    assert at.session_state["ledger"]["draft_sentences"][0]["text"] == new_text
    assert at.session_state["ledger"]["claims"][0]["reason"] == "needs_reaudit"
    assert not any("Unsaved draft edits" in item.value for item in at.error)
    send = next(button for button in at.button if button.key == "quick_send_disabled")
    assert send.disabled is True

    action = next(box for box in at.selectbox if box.key == "act_0")
    action.set_value("Mark verified")
    next(note for note in at.text_input if note.key == "note_0").set_value("checked")
    at = at.run()
    apply = next(button for button in at.button if button.label == "Apply claim actions")
    at = apply.click().run()
    quick = next(button for button in at.button if button.key == "quick_send")
    assert quick.disabled is False


def at_ledger():
    from run_agent import run_pipeline

    return run_pipeline({}, "fixture")


def test_send_blocked_then_unlocks_and_dispatches():
    outbox = APP.parent / "outbox.jsonl"
    evidence = APP.parent / "evidence-pack.json"
    outbox.unlink(missing_ok=True)
    evidence.unlink(missing_ok=True)
    try:
        at = _run()
        sends = [button for button in at.button if button.label == "Send outreach"]
        assert len(sends) == 2
        assert all(button.disabled for button in sends)

        ledger = apply_action(at.session_state["ledger"], "c2", "delete", note="source says Series A")
        ledger = apply_action(ledger, "c4", "soften")
        at.session_state["ledger"] = ledger
        at = at.run()

        quick = next(button for button in at.button if button.key == "quick_send")
        assert quick.disabled is False
        at = quick.click().run()
        assert at.session_state["sent"] is True
        assert outbox.exists()
        assert evidence.exists()

        outbox.unlink(missing_ok=True)
        evidence.unlink(missing_ok=True)
        full = next(
            button
            for button in at.button
            if button.label == "Send outreach" and button.key is None
        )
        at = full.click().run()
        assert outbox.exists()
        assert evidence.exists()
    finally:
        outbox.unlink(missing_ok=True)
        evidence.unlink(missing_ok=True)
