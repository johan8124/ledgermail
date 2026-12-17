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
