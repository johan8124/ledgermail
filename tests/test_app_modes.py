"""First-load mode and mode-selector behavior in the Streamlit app."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app.py"


def test_first_load_is_curated_even_with_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "placeholder-not-a-real-key")
    at = AppTest.from_file(APP, default_timeout=60).run()

    assert len(at.exception) == 0
    assert at.session_state["ledger"]["meta"]["mode"] == "fixture"
    assert any("Active mode:** Curated demo" in item.value for item in at.markdown)


def test_live_selection_is_still_available():
    at = AppTest.from_file(APP, default_timeout=60).run()
    options = at.selectbox[0].options

    assert "auto (live if key)" in options
    assert "Curated demo (2 seeded defects)" in options
    assert "live (requires key)" in options

    at.selectbox[0].set_value("live (requires key)")
    at = at.run()
    assert at.selectbox[0].value == "live (requires key)"
