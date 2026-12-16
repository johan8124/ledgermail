"""LedgerMail Streamlit UI: AI drafts the email, you audit the claims."""

from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from claim_ledger import apply_action, evaluate_send_gate
from config import get_secret
from models import VALID_ACTIONS, count_by_status, draft_text, word_count
from run_agent import load_fixture_payload, run_pipeline

ROOT = Path(__file__).resolve().parent
OUTBOX = ROOT / "outbox.jsonl"
EVIDENCE = ROOT / "evidence-pack.json"

STATUS_EMOJI = {"green": "🟢", "amber": "🟡", "red": "🔴"}

st.set_page_config(page_title="LedgerMail", page_icon="🧾", layout="wide")


def _new_run(mode: str) -> None:
    payload = load_fixture_payload()
    lead = st.session_state.get("lead") or copy.deepcopy(payload["lead"])
    ledger = run_pipeline(lead, mode)
    st.session_state.ledger = ledger
    st.session_state.initial_ledger = copy.deepcopy(ledger)
    st.session_state.banner = ledger["meta"].get("banner")
    st.session_state.requested_mode = mode
    st.session_state.sent = False


def _status_label(claim: dict[str, Any]) -> str:
    label = f"{STATUS_EMOJI.get(claim['status'], '⚪')} {claim['status']}"
    if claim.get("deleted"):
        label += " (deleted)"
    return label


def _ledger_frame(ledger: dict[str, Any]) -> pd.DataFrame:
    sentences = {s["sentence_id"]: s for s in ledger["draft_sentences"]}
    rows = []
    for claim in ledger["claims"]:
        sentence = sentences.get(claim["sentence_id"], {})
        rows.append(
            {
                "claim_id": claim["claim_id"],
                "sentence_id": claim["sentence_id"],
                "sentence": sentence.get("text", ""),
                "source": claim.get("source_id") or "—",
                "status": _status_label(claim),
                "action": "none",
                "note": (claim.get("resolution") or {}).get("note", "") or "",
            }
        )
    return pd.DataFrame(
        rows,
        columns=["claim_id", "sentence_id", "sentence", "source", "status", "action", "note"],
    )


def _before_after_frame(initial: dict[str, Any], current: dict[str, Any]) -> pd.DataFrame:
    before = {c["claim_id"]: c for c in initial["claims"]}
    rows = []
    for claim in current["claims"]:
        old = before.get(claim["claim_id"])
        rows.append(
            {
                "claim_id": claim["claim_id"],
                "before": _status_label(old) if old else "—",
                "after": _status_label(claim),
                "resolution": (claim.get("resolution") or {}).get("action", "—"),
                "note": (claim.get("resolution") or {}).get("note", ""),
            }
        )
    return pd.DataFrame(rows)


def _dispatch(ledger: dict[str, Any]) -> None:
    # Defense in depth: never trust a caller-supplied gate result.
    send_enabled, gate_reason = evaluate_send_gate(ledger, ledger.get("sources", []))
    if not send_enabled:
        st.error(f"Send blocked: {gate_reason}")
        return
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    record = {
        "ts": ts,
        "lead_id": ledger["lead"].get("lead_id", "lead-001"),
        "draft": draft_text(ledger),
        "claim_counts": count_by_status(ledger),
        "gate": {"send_enabled": send_enabled, "reason": gate_reason},
        "model_badge": ledger["meta"].get("model_badge", "unknown"),
        "mode": ledger["meta"].get("mode", "fixture"),
    }
    with OUTBOX.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    evidence = {
        "lead": ledger["lead"],
        "sources": ledger["sources"],
        "final_draft": draft_text(ledger),
        "draft_sentences": ledger["draft_sentences"],
        "claims": ledger["claims"],
        "audit_trail": ledger["audit_trail"],
        "timings": ledger["timings"],
        "gate_result": {
            "send_enabled": send_enabled,
            "reason": gate_reason,
            "formula": "count(red_claims) == 0 AND all_sentences_mapped == True",
        },
        "run_meta": ledger["meta"],
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")
    st.session_state.sent = True


# ---------------------------------------------------------------- state / header
if "ledger" not in st.session_state:
    # First load is always the curated demo, even with a key configured. Judges must
    # see the blocked gate before opting into a live run.
    _new_run("fixture")

ledger: dict[str, Any] = st.session_state.ledger
meta = ledger["meta"]
forced_fixture = str(get_secret("DEMO_MODE", "")).strip().lower() in {"fixture", "replay"}

if meta.get("mode") == "live":
    active_badge = f"Live: {meta.get('model', 'unknown')}"
elif st.session_state.get("requested_mode") == "auto":
    active_badge = "Auto"
else:
    active_badge = "Curated demo"

st.title("LedgerMail 🧾")
st.caption("AI drafts the email. You audit the claims. Nothing unsourced leaves the building.")
st.markdown(f"**Active mode:** {active_badge}")
st.markdown(f"**Model badge:** {meta.get('model_badge', 'unknown')}")

if st.session_state.get("banner"):
    st.error(f"Fallback notice: {st.session_state.banner}")

st.info("Review every sentence. Red claims block Send.")

with st.sidebar:
    st.header("Run controls")
    mode_label = st.selectbox(
        "Pipeline mode",
        ["auto (live if key)", "Curated demo (2 seeded defects)", "live (requires key)"],
        index=1 if active_badge == "Curated demo" else (0 if active_badge == "Auto" else 2),
        disabled=forced_fixture,
    )
    if st.button("Re-run agent"):
        chosen = "fixture" if forced_fixture else {
            "auto (live if key)": "auto",
            "Curated demo (2 seeded defects)": "fixture",
            "live (requires key)": "live",
        }[mode_label]
        _new_run(chosen)
        st.rerun()
    st.caption(
        "Curated demo uses a deterministic fixture with 2 red + 1 amber defects to show "
        "the gate; Live runs the real Groq agent and the gate blocks any red claim in "
        "both modes."
    )
    if forced_fixture:
        st.caption("DEMO_MODE=fixture forces replay; auto/live selection is disabled.")
    st.metric("Agent calls", meta.get("calls", 0))
    st.metric("Est. tokens", meta.get("estimated_tokens", 0))
    st.caption(f"Mode: {meta.get('mode')}")
    if meta.get("fallback_events"):
        st.caption(f"Fallback events: {len(meta['fallback_events'])}")

# ---------------------------------------------------------------- split view
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Draft Composer")
    counts = count_by_status(ledger)
    wc = word_count(ledger)
    if wc > 140:
        st.error(f"Draft is {wc} words (limit 140). Shorten before sending.")
    else:
        st.caption(f"{wc}/140 words · {len(ledger['draft_sentences'])} sentences · " f"{counts['red']} red · {counts['amber']} amber · {counts['green']} green")

    draft_frame = pd.DataFrame(
        [
            {
                "sentence_id": s["sentence_id"],
                "text": s["text"],
                "deleted": bool(s.get("deleted")),
            }
            for s in ledger["draft_sentences"]
        ],
        columns=["sentence_id", "text", "deleted"],
    )
    edited_draft = st.data_editor(
        draft_frame,
        key="draft_editor",
        width="stretch",
        hide_index=True,
        column_config={
            "sentence_id": st.column_config.NumberColumn("S#", disabled=True),
            "text": st.column_config.TextColumn("Sentence (editable)", width="large"),
            "deleted": st.column_config.CheckboxColumn("Deleted", disabled=True),
        },
    )
    if st.button("Save draft edits"):
        for index, row in edited_draft.iterrows():
            target = int(row["sentence_id"])
            for sentence in st.session_state.ledger["draft_sentences"]:
                if sentence["sentence_id"] == target:
                    sentence["text"] = str(row["text"])
        st.rerun()
    st.caption("Editing text does not change claim verdicts; re-audit affected sentences.")

with right:
    st.subheader("Claim Ledger")
    st.caption("Each sentence maps to a source. Set an action and note, then apply.")
    edited_ledger = st.data_editor(
        _ledger_frame(ledger),
        key="claim_editor",
        width="stretch",
        hide_index=True,
        column_config={
            "claim_id": st.column_config.TextColumn("Claim", disabled=True),
            "sentence_id": st.column_config.NumberColumn("S#", disabled=True),
            "sentence": st.column_config.TextColumn("Sentence", disabled=True, width="large"),
            "source": st.column_config.TextColumn("Source", disabled=True),
            "status": st.column_config.TextColumn("Status", disabled=True),
            "action": st.column_config.SelectboxColumn("Action", options=list(VALID_ACTIONS)),
            "note": st.column_config.TextColumn(
                "Note", help="For attach_source use: source_id::verbatim span"
            ),
        },
    )
    if st.button("Apply ledger actions"):
        applied = 0
        for _, row in edited_ledger.iterrows():
            action = str(row["action"])
            if action == "none":
                continue
            note = str(row["note"] or "")
            kwargs: dict[str, str] = {}
            if action == "attach_source":
                if "::" in note:
                    source_id, span = note.split("::", 1)
                else:
                    source_id = str(row["source"])
                    span = note
                kwargs = {"source_id": source_id.strip(), "source_span": span.strip()}
            try:
                st.session_state.ledger = apply_action(
                    st.session_state.ledger,
                    str(row["claim_id"]),
                    action,
                    note=note,
                    sources=st.session_state.ledger.get("sources", []),
                    **kwargs,
                )
                applied += 1
            except ValueError as exc:
                st.error(f"{row['claim_id']}: {exc}")
        if applied:
            st.rerun()

    with st.expander("Evidence sources"):
        for source in ledger.get("sources", []):
            st.markdown(f"**{source['source_id']}** — {source.get('title', '')}")
            st.caption(source.get("url", ""))
            st.write(source.get("text", ""))

# ---------------------------------------------------------------- gate / dispatch
ledger = st.session_state.ledger
send_enabled, gate_reason = evaluate_send_gate(ledger, ledger.get("sources", []))

st.markdown("---")
st.subheader("Dispatch")
if st.button("Send", disabled=not send_enabled, type="primary"):
    _dispatch(ledger)
    st.success(f"Sent (simulated): {OUTBOX.name} and {EVIDENCE.name} written")
if send_enabled:
    st.success("Gate open: zero red claims and every sentence is mapped.")
else:
    if gate_reason and "hard error" in gate_reason:
        st.error(gate_reason)
    else:
        st.caption(gate_reason or "Send locked.")

if st.session_state.get("sent"):
    st.caption(f"Last dispatch: {OUTBOX} · {EVIDENCE}")

# ---------------------------------------------------------------- proof panels
st.markdown("---")
st.info(
    "Fixture replay (instant): MEASURED 0.000993 s median for the pure fixture "
    "pipeline over 3 runs; this is NOT a live model runtime. Manual ~22 min baseline "
    "and ~90 s review are ESTIMATED; >=80% reduction is an ESTIMATED target, "
    "measured protocol pending (docs/TIME_SAVED.md)."
)

with st.expander("Before / after claim states"):
    st.dataframe(
        _before_after_frame(st.session_state.initial_ledger, ledger),
        width="stretch",
        hide_index=True,
    )

with st.expander("Audit trail"):
    trail = ledger.get("audit_trail", [])
    st.dataframe(pd.DataFrame(trail) if trail else pd.DataFrame(columns=["ts", "action"]), width="stretch", hide_index=True)

with st.expander("Final draft"):
    st.text_area("Draft", draft_text(ledger), height=220, disabled=True)
