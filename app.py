"""LedgerMail — a founder's audit workspace for AI-drafted outreach."""

from __future__ import annotations

import copy
import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from claim_ledger import apply_action, evaluate_send_gate
from config import get_secret, groq_model
from models import count_by_status, draft_text, word_count
from run_agent import load_fixture_payload, run_pipeline

ROOT = Path(__file__).resolve().parent
OUTBOX = ROOT / "outbox.jsonl"
EVIDENCE = ROOT / "evidence-pack.json"

STATUS_TEXT = {"green": "VERIFIED", "amber": "REVIEW", "red": "BLOCKED"}
CLAIM_LABELS = {
    "c1": "SOC2 pain point",
    "c2": "Series B milestone",
    "c3": "Fintech compliance focus",
    "c4": "Team doubled",
    "c5": "Q3 SOC2 priority",
    "c6": "12k evidence items",
    "c7": "Intro call request",
}
SOURCE_LABELS = {
    "site_scrape": "Website",
    "linkedin_profile": "Careers page",
    "crm_notes": "CRM note",
    None: "None",
}
SOURCE_LABEL_TO_ID = {label: key for key, label in SOURCE_LABELS.items() if key}
ACTION_TO_RESOLUTION = {
    "Delete sentence": "delete",
    "Soften to question": "soften",
    "Mark verified": "mark_verified",
    "Attach source": "attach_source",
}

st.set_page_config(page_title="LedgerMail", layout="wide")

st.markdown(
    """
<style>
  .stApp { background: #F8F7F4; color: #111827; }
  .block-container { max-width: 1280px; padding-top: 1.4rem; padding-bottom: 2rem; }
  #MainMenu, footer, .stDeployButton { visibility: hidden; }
  .brand { font-family: Georgia, 'Times New Roman', serif; font-size: 2.1rem; font-weight: 700;
           letter-spacing: -0.02em; color: #111827; margin-bottom: 0.1rem; }
  .tagline { color: #4B5563; font-size: 0.95rem; margin-bottom: 1rem; }
  .card { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px;
          padding: 0.85rem 1rem; margin-bottom: 0.8rem; }
  .lead-card { background: #FFFFFF; border: 1px solid #E5E7EB; border-left: 3px solid #111827;
               border-radius: 8px; padding: 0.75rem 1rem; font-size: 0.9rem; }
  .lead-name { color: #111827; font-weight: 600; }
  .lead-note { color: #4B5563; margin-top: 0.25rem; }
  .status-strip { color: #4B5563; font-size: 0.86rem; letter-spacing: 0.01em;
                  border-top: 1px solid #E5E7EB; padding-top: 0.55rem; margin: 0.6rem 0 1rem; }
  .metric-card { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px;
                 padding: 0.75rem 0.9rem; }
  .metric-label { color: #4B5563; font-size: 0.72rem; text-transform: uppercase;
                  letter-spacing: 0.08em; }
  .metric-value { color: #111827; font-family: Georgia, 'Times New Roman', serif;
                  font-size: 1.35rem; margin-top: 0.15rem; }
  .metric-note { color: #4B5563; font-size: 0.72rem; margin-top: 0.1rem; }
  .blocker { color: #B91C1C; font-size: 0.9rem; line-height: 1.45; }
  .verified { color: #15803D; }
  .review { color: #B45309; }
  .blocked { color: #B91C1C; }
  .email-card { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px;
                padding: 1rem 1.1rem; font-family: Georgia, 'Times New Roman', serif;
                line-height: 1.6; color: #111827; }
  .source-card { border-bottom: 1px solid #E5E7EB; padding: 0.4rem 0; font-size: 0.86rem; }
  .source-card:last-child { border-bottom: none; }
  .stDataFrame { border: 1px solid #E5E7EB; border-radius: 8px; }
  .stButton > button { border-radius: 6px; }
  h1, h2, h3 { font-family: Georgia, 'Times New Roman', serif; color: #111827; }
</style>
""",
    unsafe_allow_html=True,
)


def _esc(value: Any) -> str:
    return html.escape(str(value))


def _new_run(mode: str) -> None:
    payload = load_fixture_payload()
    lead = st.session_state.get("lead") or copy.deepcopy(payload["lead"])
    ledger = run_pipeline(lead, mode)
    st.session_state.ledger = ledger
    st.session_state.initial_ledger = copy.deepcopy(ledger)
    st.session_state.banner = ledger["meta"].get("banner")
    st.session_state.requested_mode = mode
    st.session_state.sent = False


def claim_label(claim: dict[str, Any]) -> str:
    return CLAIM_LABELS.get(claim.get("claim_id"), str(claim.get("claim_text", "Claim"))[:38])


def source_label(claim: dict[str, Any]) -> str:
    return SOURCE_LABELS.get(claim.get("source_id"), "None")


def status_label(claim: dict[str, Any]) -> str:
    base = STATUS_TEXT.get(claim.get("status"), "REVIEW")
    if claim.get("deleted"):
        return f"{base} · DROPPED"
    return base


def blocker_line(ledger: dict[str, Any]) -> str:
    reds = [
        claim
        for claim in ledger["claims"]
        if claim.get("status") == "red" and not claim.get("deleted")
    ]
    if not reds:
        return "Send is ready."
    parts = []
    for claim in reds:
        text = str(claim.get("claim_text", ""))
        span = str(claim.get("source_span", ""))
        if "Series B" in text and "Series A" in span:
            parts.append("the Series B line contradicts the website's Series A")
        elif "doubled" in text.lower():
            parts.append("the 'team doubled' line is inferred from a careers page")
        elif span:
            parts.append(f"'{text[:60]}' lacks support in its cited source")
        else:
            parts.append(f"'{text[:60]}' is unverified")
    return f"Blocked by {len(reds)} claims: " + "; ".join(parts) + "."


def _draft_frame(ledger: dict[str, Any]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "#": sentence["sentence_id"],
                "Sentence": sentence["text"],
                "Drop": bool(sentence.get("deleted")),
            }
            for sentence in sorted(ledger["draft_sentences"], key=lambda s: s["sentence_id"])
        ],
        columns=["#", "Sentence", "Drop"],
    )


def _ledger_frame(ledger: dict[str, Any]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Status": status_label(claim),
                "Claim": claim_label(claim),
                "Source": source_label(claim),
                "Action": "—",
                "Note": "",
            }
            for claim in ledger["claims"]
        ],
        columns=["Status", "Claim", "Source", "Action", "Note"],
    )


def _audit_frame(ledger: dict[str, Any]) -> pd.DataFrame:
    labels = {claim["claim_id"]: claim_label(claim) for claim in ledger["claims"]}
    rows = [
        {
            "When": entry.get("ts", ""),
            "Actor": entry.get("actor", ""),
            "Action": entry.get("action", ""),
            "Claim": labels.get(entry.get("claim_id"), entry.get("claim_id", "")),
            "Before": entry.get("before", ""),
            "After": entry.get("after", ""),
            "Note": entry.get("note", ""),
        }
        for entry in ledger.get("audit_trail", [])
    ]
    return pd.DataFrame(rows, columns=["When", "Actor", "Action", "Claim", "Before", "After", "Note"])


def _before_after_frame(initial: dict[str, Any], current: dict[str, Any]) -> pd.DataFrame:
    before = {claim["claim_id"]: claim for claim in initial["claims"]}
    rows = []
    for claim in current["claims"]:
        old = before.get(claim["claim_id"])
        rows.append(
            {
                "Claim": claim_label(claim),
                "Before": status_label(old) if old else "—",
                "After": status_label(claim),
                "Resolution": (claim.get("resolution") or {}).get("action", "—"),
            }
        )
    return pd.DataFrame(rows, columns=["Claim", "Before", "After", "Resolution"])


def _dispatch(ledger: dict[str, Any]) -> None:
    # Defense in depth: re-check the gate at the dispatch boundary.
    send_enabled, reason = evaluate_send_gate(ledger, ledger.get("sources", []))
    if not send_enabled:
        st.error(f"Send blocked: {reason}")
        return
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    record = {
        "ts": ts,
        "lead_id": ledger["lead"].get("lead_id", "lead-001"),
        "draft": draft_text(ledger),
        "claim_counts": count_by_status(ledger),
        "gate": {"send_enabled": True, "reason": reason},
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
            "send_enabled": True,
            "reason": reason,
            "formula": "count(red_claims) == 0 AND all_sentences_mapped == True",
        },
        "run_meta": ledger["meta"],
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")
    st.session_state.sent = True


# ------------------------------------------------------------------ state
if "ledger" not in st.session_state:
    _new_run("fixture")

ledger: dict[str, Any] = st.session_state.ledger
meta = ledger["meta"]
requested = st.session_state.get("requested_mode", "fixture")
forced_fixture = str(get_secret("DEMO_MODE", "")).strip().lower() in {"fixture", "replay"}
counts = count_by_status(ledger)
word_total = word_count(ledger)
send_enabled, gate_reason = evaluate_send_gate(ledger, ledger.get("sources", []))
is_fixture = meta.get("mode") == "fixture"

# ------------------------------------------------------------------ header
st.markdown('<div class="brand">LedgerMail</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="tagline">AI drafts the email. You audit the claims. '
    "Nothing unsourced leaves the building.</div>",
    unsafe_allow_html=True,
)

lead = ledger["lead"]
st.markdown(
    '<div class="lead-card">'
    f'<span class="lead-name">{_esc(lead.get("name", "Lead"))} · '
    f'{_esc(lead.get("role", "Role"))} · {_esc(lead.get("company", "Company"))}</span>'
    f'<div class="lead-note">Inbound note: {_esc(lead.get("note", ""))}</div>'
    "</div>",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="status-strip">'
    f'{len(ledger["draft_sentences"])} sentences · {word_total} words · '
    f'{counts["red"]} blocked · {"Send locked" if not send_enabled else "Send ready"}'
    "</div>",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("Run")
    live_label = f"Live analysis — Groq {groq_model()}"
    options = ["Demo workspace (Northstar)", live_label, "Auto (live if key)"]
    labels_to_modes = {
        "Demo workspace (Northstar)": "fixture",
        live_label: "live",
        "Auto (live if key)": "auto",
    }
    default_index = 1 if requested == "live" else (2 if requested == "auto" else 0)
    mode_label = st.selectbox(
        "Pipeline", options, index=default_index, disabled=forced_fixture, label_visibility="collapsed"
    )
    if st.button("Run agent", use_container_width=True):
        _new_run("fixture" if forced_fixture else labels_to_modes[mode_label])
        st.rerun()

    with st.expander("Run details"):
        st.caption(f"Active mode: {meta.get('mode', 'unknown')}")
        st.caption(f"Model: {meta.get('model', 'none' if is_fixture else 'unknown')}")
        st.caption(f"Calls: {meta.get('calls', 0)}")
        st.caption(f"Est. tokens: {meta.get('estimated_tokens', 0)}")
        st.caption(f"Fallback events: {len(meta.get('fallback_events', []))}")
        if st.session_state.get("banner"):
            st.caption(f"Run note: {st.session_state.banner}")

    st.caption(
        "Synthetic demo data. Live run ~2.3 s (measured); manual baseline and review "
        "are estimates documented in TIME_SAVED.md."
    )

# ------------------------------------------------------------------ split view
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Draft composer")
    draft_editor = st.data_editor(
        _draft_frame(ledger),
        key="draft_editor",
        use_container_width=True,
        hide_index=True,
        height=260,
        column_config={
            "#": st.column_config.NumberColumn("#", width=45, disabled=True),
            "Sentence": st.column_config.TextColumn("Sentence", width=500),
            "Drop": st.column_config.CheckboxColumn("Drop", width=60, disabled=True),
        },
    )
    if st.button("Save draft edits"):
        for _, row in draft_editor.iterrows():
            target = int(row["#"])
            for sentence in st.session_state.ledger["draft_sentences"]:
                if sentence["sentence_id"] == target:
                    sentence["text"] = str(row["Sentence"])
        st.rerun()
    st.caption("Editing text does not change claim verdicts; re-audit affected sentences.")

with right:
    st.subheader("Claim ledger")
    claim_order = [claim["claim_id"] for claim in ledger["claims"]]
    st.session_state.claim_order = claim_order
    claim_editor = st.data_editor(
        _ledger_frame(ledger),
        key="claim_editor",
        use_container_width=True,
        hide_index=True,
        height=300,
        column_config={
            "Status": st.column_config.TextColumn("Status", width=105, disabled=True),
            "Claim": st.column_config.TextColumn("Claim", width=140, disabled=True),
            "Source": st.column_config.TextColumn("Source", width=85, disabled=True),
            "Action": st.column_config.SelectboxColumn(
                "Action",
                width=145,
                options=["—", "Delete sentence", "Soften to question", "Mark verified", "Attach source"],
            ),
            "Note": st.column_config.TextColumn("Note", width=100),
        },
    )

    if st.button("Apply claim actions"):
        applied = 0
        for index, row in claim_editor.iterrows():
            action = str(row["Action"])
            if action == "—":
                continue
            claim_id = claim_order[index]
            note = str(row["Note"] or "").strip()
            kwargs: dict[str, str] = {}
            if action == "Mark verified" and not note:
                st.error(f"{claim_label(ledger['claims'][index])}: a note is required to verify.")
                continue
            if action == "Attach source":
                if "::" not in note:
                    st.error("Attach source needs 'Source::verbatim span' in the note.")
                    continue
                source_name, span = note.split("::", 1)
                source_id = SOURCE_LABEL_TO_ID.get(source_name.strip(), source_name.strip())
                kwargs = {"source_id": source_id, "source_span": span.strip()}
            try:
                st.session_state.ledger = apply_action(
                    st.session_state.ledger,
                    claim_id,
                    ACTION_TO_RESOLUTION[action],
                    note=note,
                    sources=st.session_state.ledger.get("sources", []),
                    **kwargs,
                )
                applied += 1
            except ValueError as exc:
                st.error(f"{claim_label(ledger['claims'][index])}: {exc}")
        if applied:
            st.rerun()

    with st.expander("Evidence", expanded=True):
        for source in ledger.get("sources", []):
            text = str(source.get("text", ""))
            st.markdown(
                '<div class="source-card">'
                f'<strong>{_esc(source.get("title", source.get("source_id", "Source")))}</strong> — '
                f"{_esc(text[:240])}"
                "</div>",
                unsafe_allow_html=True,
            )
        blocked = [c for c in ledger["claims"] if c.get("status") == "red" and not c.get("deleted")]
        for claim in blocked:
            draft_line = ""
            sentence = next(
                (s for s in ledger["draft_sentences"] if s["sentence_id"] == claim["sentence_id"]),
                {},
            )
            draft_line = str(sentence.get("text", ""))
            st.markdown(
                '<div class="source-card">'
                f'<strong>{_esc(claim_label(claim))}</strong>: draft says '
                f"'{_esc(draft_line)}'; cited source says "
                f"'{_esc(claim.get('source_span', 'no span'))}'."
                "</div>",
                unsafe_allow_html=True,
            )

# ------------------------------------------------------------------ dispatch
ledger = st.session_state.ledger
send_enabled, gate_reason = evaluate_send_gate(ledger, ledger.get("sources", []))

st.markdown("---")
st.subheader("Dispatch")
if send_enabled:
    if st.button("Send outreach", type="primary"):
        _dispatch(ledger)
        st.success("Dispatched. Wrote outbox.jsonl and evidence-pack.json.")
else:
    st.button("Send outreach", disabled=True, type="primary")
    st.markdown(f'<div class="blocker">{_esc(blocker_line(ledger))}</div>', unsafe_allow_html=True)
if st.session_state.get("sent"):
    st.caption("Last dispatch: outbox.jsonl and evidence-pack.json in the project folder.")

# ------------------------------------------------------------------ proof panels
with st.expander("Audit trail"):
    trail = _audit_frame(ledger)
    st.data_editor(trail, use_container_width=True, hide_index=True, disabled=True)

with st.expander("Before / after"):
    st.data_editor(
        _before_after_frame(st.session_state.initial_ledger, ledger),
        use_container_width=True,
        hide_index=True,
        disabled=True,
    )

with st.expander("Final email"):
    body = _esc(draft_text(ledger)).replace("\n", "<br>")
    st.markdown(f'<div class="email-card">{body}</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ time strip
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(
        '<div class="metric-card"><div class="metric-label">Manual first-touch</div>'
        '<div class="metric-value">~22 min</div><div class="metric-note">estimate</div></div>',
        unsafe_allow_html=True,
    )
with c2:
    if is_fixture:
        st.markdown(
            '<div class="metric-card"><div class="metric-label">Demo replay</div>'
            '<div class="metric-value">&lt;1 ms</div><div class="metric-note">measured</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="metric-card"><div class="metric-label">Agent live run</div>'
            '<div class="metric-value">~2.3 s</div><div class="metric-note">measured</div></div>',
            unsafe_allow_html=True,
        )
with c3:
    st.markdown(
        '<div class="metric-card"><div class="metric-label">Human review</div>'
        '<div class="metric-value">~90 s</div><div class="metric-note">estimate</div></div>',
        unsafe_allow_html=True,
    )
st.caption("≥80% prep-time target; full measurement protocol in docs/TIME_SAVED.md.")
