"""LedgerMail — an editorial audit workspace for AI-drafted outreach."""

from __future__ import annotations

import copy
import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st

from claim_ledger import apply_action, evaluate_send_gate, invalidate_edited_sentences
from config import get_secret, groq_model
from models import count_by_status, draft_text, label_for_claim, word_count
from run_agent import load_fixture_payload, run_pipeline

ROOT = Path(__file__).resolve().parent
OUTBOX = ROOT / "outbox.jsonl"
EVIDENCE = ROOT / "evidence-pack.json"

STATUS_TEXT = {"green": "VERIFIED", "amber": "REVIEW", "red": "BLOCKED"}
PILL_CLASS = {"green": "verified", "amber": "review", "red": "blocked"}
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
ACTION_OPTIONS = ["— No change —", *ACTION_TO_RESOLUTION.keys()]

st.set_page_config(page_title="LedgerMail", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@500&display=swap');
:root {
  --paper: #F7F5F0;
  --surface: #FFFFFF;
  --ink: #111827;
  --slate: #4B5563;
  --line: #E5E7EB;
  --red: #B91C1C;
  --amber: #B45309;
  --green: #15803D;
}
html { -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }
.stApp {
  background: var(--paper);
  color: var(--ink);
  font-family: 'Inter', system-ui, sans-serif;
}
.block-container { max-width: 1280px; padding-top: 2rem; padding-bottom: 2.4rem; overflow: visible; }
#dispatch-section { height: 0; overflow: hidden; }
.st-key-dispatch_bar {
  background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
  padding: 14px 16px; margin-top: 16px;
  box-shadow: 0 1px 2px rgba(17,24,39,.04), 0 8px 24px rgba(17,24,39,.04);
}
.dispatch-note { color: var(--slate); font-size: 0.8rem; margin: 0.2rem 0 0.4rem; }
@keyframes dispatchPulse {
  0% { box-shadow: 0 0 0 0 rgba(21,128,61,0.35); }
  100% { box-shadow: 0 0 0 12px rgba(21,128,61,0); }
}
.dispatch-highlight { animation: dispatchPulse 1.2s ease-out; border-radius: 12px; }
#MainMenu, footer, .stDeployButton { visibility: hidden; }
h1, h2, h3, .wordmark {
  font-family: 'Fraunces', Georgia, serif;
  color: var(--ink);
  text-wrap: balance;
}
.wordmark { font-size: 2.2rem; font-weight: 700; letter-spacing: -0.025em; line-height: 1.1; }
.tagline { color: var(--slate); font-size: 0.94rem; margin: 0.15rem 0 1rem; text-wrap: pretty; }
.lead-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-left: 3px solid var(--ink);
  border-radius: 12px;
  padding: 0.85rem 1.05rem;
  box-shadow: 0 1px 2px rgba(17,24,39,.04), 0 8px 24px rgba(17,24,39,.04);
}
.lead-name { font-weight: 600; color: var(--ink); }
.lead-note { color: var(--slate); font-size: 0.88rem; margin-top: 0.3rem; text-wrap: pretty; }
.status-strip {
  display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap;
  color: var(--slate); font-size: 0.84rem;
  border-top: 1px solid var(--line); padding-top: 0.7rem; margin: 0.8rem 0 1.15rem;
}
.status-pill, .source-chip {
  display: inline-block; white-space: nowrap; word-break: keep-all;
  border-radius: 999px; padding: 2px 8px; font-size: 11px;
  letter-spacing: 0.04em; text-transform: uppercase;
}
.status-pill {
  font-family: 'IBM Plex Mono', ui-monospace, monospace; font-weight: 500;
}
.status-pill.blocked { color: var(--red); background: #FEF2F2; }
.status-pill.review { color: var(--amber); background: #FFFBEB; }
.status-pill.verified { color: var(--green); background: #F0FDF4; }
.source-chip {
  border: 1px solid var(--line); color: var(--slate); background: #FAFAF8;
}
.source-wrap { text-align: right; white-space: nowrap; }
.status-pill, .source-chip { padding-right: 8px; margin-right: 4px; }
.claim-meta { min-width: fit-content; overflow: visible; }
.claim-meta .claim-name { margin-top: 4px; }
div[data-testid="stContainer"], div[data-testid="stColumn"],
div[data-testid="stColumn"] > div {
  max-width: 100%; min-width: 0; box-sizing: border-box; overflow: visible;
}
[data-testid="stTextInput"] input { width: 100% !important; }
[data-testid="stSelectbox"] { max-width: 100%; }
.row-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
  padding: 0.65rem 0.8rem; margin-bottom: 0.5rem;
  box-shadow: 0 1px 2px rgba(17,24,39,.03);
}
.rownum, .claim-name {
  font-family: 'IBM Plex Mono', ui-monospace, monospace;
  font-size: 0.8rem; color: var(--ink); padding-top: 0.35rem;
}
.claim-name { font-family: 'Inter', sans-serif; font-weight: 600; text-wrap: balance; }
.metric-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
  padding: 0.85rem 1rem; box-shadow: 0 1px 2px rgba(17,24,39,.04), 0 8px 24px rgba(17,24,39,.04);
}
.metric-label {
  color: var(--slate); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.09em;
}
.metric-value {
  font-family: 'IBM Plex Mono', ui-monospace, monospace;
  font-variant-numeric: tabular-nums; font-size: 1.35rem; color: var(--ink); margin-top: 0.25rem;
}
.metric-note { color: var(--slate); font-size: 0.72rem; margin-top: 0.15rem; }
.blocker { color: var(--red); font-size: 0.9rem; line-height: 1.5; text-wrap: pretty; }
.source-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
  padding: 0.65rem 0.8rem; margin-bottom: 0.45rem;
}
.source-title { font-weight: 600; color: var(--ink); }
.source-text { color: var(--slate); font-size: 0.84rem; margin-top: 0.3rem; text-wrap: pretty; }
.conflict { font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: 0.78rem; }
.email-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
  padding: 1.15rem 1.25rem; font-family: 'Fraunces', Georgia, serif;
  line-height: 1.65; color: var(--ink); box-shadow: 0 8px 24px rgba(17,24,39,.04);
}
.audit-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
.audit-table th {
  text-align: left; color: var(--slate); font-weight: 600;
  border-bottom: 1px solid var(--line); padding: 0.4rem 0.5rem;
}
.audit-table td { border-bottom: 1px solid var(--line); padding: 0.45rem 0.5rem; color: var(--ink); }
.stButton > button { border-radius: 8px; transition: transform 150ms ease-out, box-shadow 150ms ease-out; }
.stButton > button:active { transform: scale(0.97); }
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] > div,
[data-testid="stTextArea"] textarea {
  font-family: 'Inter', sans-serif;
}
[data-testid="stTextArea"] textarea { resize: none !important; line-height: 1.45; }
div[data-testid="stContainer"] { border-radius: 10px; }
</style>
""",
    unsafe_allow_html=True,
)


def _esc(value: Any) -> str:
    return html.escape(str(value))


def _clear_widget_state(prefixes: tuple[str, ...]) -> None:
    for key in list(st.session_state.keys()):
        if key.startswith(prefixes):
            del st.session_state[key]


def _new_run(mode: str) -> None:
    payload = load_fixture_payload()
    lead = st.session_state.get("lead") or copy.deepcopy(payload["lead"])
    ledger = run_pipeline(lead, mode)
    st.session_state.ledger = ledger
    st.session_state.initial_ledger = copy.deepcopy(ledger)
    st.session_state.banner = ledger["meta"].get("banner")
    st.session_state.requested_mode = mode
    st.session_state.sent = False
    st.session_state["apply_toast"] = ""
    st.session_state["scroll_to_dispatch"] = False
    st.session_state["draft_nonce"] = 0
    _clear_widget_state(("draft_", "drop_", "act_", "note_"))


def claim_label(claim: dict[str, Any]) -> str:
    return label_for_claim(claim)


def source_label(claim: dict[str, Any]) -> str:
    return SOURCE_LABELS.get(claim.get("source_id"), "None")


def pill(claim: dict[str, Any]) -> str:
    status = claim.get("status", "amber")
    return f'<span class="status-pill {PILL_CLASS.get(status, "review")}">{STATUS_TEXT.get(status, "REVIEW")}</span>'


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
        label = claim_label(claim)
        reason = claim.get("reason")
        if reason == "needs_reaudit":
            parts.append(f"'{label}' was edited and needs re-audit")
        elif reason == "contradicted":
            parts.append(f"'{label}' contradicts its cited source")
        elif reason in ("inferred", "unsupported_source_span"):
            parts.append(f"'{label}' is not supported by its cited source")
        elif claim.get("source_span"):
            parts.append(f"'{label}' lacks support in its cited source")
        else:
            parts.append(f"'{label}' is unverified")
    return f"Blocked by {len(reds)} claims: " + "; ".join(parts) + "."


def html_table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{_esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<table class="audit-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def _dispatch(ledger: dict[str, Any]) -> bool:
    # Defense in depth: re-check the gate at the dispatch boundary.
    send_enabled, reason = evaluate_send_gate(ledger, ledger.get("sources", []))
    if not send_enabled:
        st.error(f"Send blocked: {reason}")
        return False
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
    try:
        EVIDENCE.write_text(
            json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        with OUTBOX.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as exc:
        st.error(f"Dispatch failed: could not write evidence artifacts ({type(exc).__name__})")
        return False
    st.session_state.sent = True
    return True


def _render_send_button(key: str | None) -> bool:
    current = st.session_state.ledger
    enabled, _ = evaluate_send_gate(current, current.get("sources", []))
    if enabled:
        if st.button("Send outreach", type="primary", key=key):
            if _dispatch(current):
                st.success("Dispatched. Wrote outbox.jsonl and evidence-pack.json.")
                return True
    else:
        st.button("Send outreach", disabled=True, type="primary", key=key)
    return False


def _draft_key(sentence_id: int) -> str:
    return f"draft_{sentence_id}_{st.session_state.get('draft_nonce', 0)}"


def _bump_draft_nonce() -> None:
    _clear_widget_state(("draft_",))
    st.session_state["draft_nonce"] = st.session_state.get("draft_nonce", 0) + 1


def _has_unsaved_draft_edits(ledger: dict[str, Any]) -> bool:
    for sentence in ledger["draft_sentences"]:
        if sentence.get("deleted"):
            continue
        key = _draft_key(sentence["sentence_id"])
        if key not in st.session_state:
            continue
        if str(st.session_state[key]).strip() != str(sentence["text"]).strip():
            return True
    return False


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

# ------------------------------------------------------------------ header
st.markdown('<div class="wordmark">LedgerMail</div>', unsafe_allow_html=True)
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
    f'<span>{len(ledger["draft_sentences"])} sentences · {word_total} words</span>'
    f'<span class="status-pill {"blocked" if counts["red"] else "verified"}">{counts["red"]} blocked</span>'
    f'<span>{"Send locked" if not send_enabled else "Send ready"}</span>'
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
        st.caption(f"Model: {meta.get('model', 'none')}")
        st.caption(f"Calls: {meta.get('calls', 0)}")
        st.caption(f"Est. tokens: {meta.get('estimated_tokens', 0)}")
        st.caption(f"Fallback events: {len(meta.get('fallback_events', []))}")
        if st.session_state.get("banner"):
            st.caption(f"Run note: {st.session_state.banner}")

# ------------------------------------------------------------------ split view
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Draft composer")
    for sentence in sorted(ledger["draft_sentences"], key=lambda s: s["sentence_id"]):
        sid = sentence["sentence_id"]
        with st.container(border=True):
            col_no, col_text, col_drop = st.columns(
                [0.45, 5.2, 0.9], vertical_alignment="center"
            )
            with col_no:
                st.markdown(f'<div class="rownum">{sid}</div>', unsafe_allow_html=True)
            with col_text:
                st.text_area(
                    f"Sentence {sid}",
                    value=sentence["text"],
                    key=_draft_key(sid),
                    height=70,
                    label_visibility="collapsed",
                )
            with col_drop:
                st.checkbox(
                    "Drop",
                    value=bool(sentence.get("deleted")),
                    key=f"drop_{sid}",
                    disabled=True,
                    label_visibility="collapsed",
                )

    if st.button("Save draft edits"):
        updated = copy.deepcopy(st.session_state.ledger)
        for sentence in updated["draft_sentences"]:
            sentence["text"] = str(st.session_state[_draft_key(sentence["sentence_id"])])
        st.session_state.ledger = invalidate_edited_sentences(updated)
        for sentence in st.session_state.ledger["draft_sentences"]:
            sentence["audited_text"] = str(sentence["text"])
        st.rerun()
    st.caption("Edited sentences become blocked claims until they are re-audited.")

with right:
    st.subheader("Claim ledger")
    claim_order = [claim["claim_id"] for claim in ledger["claims"]]
    st.session_state.claim_order = claim_order
    for index, claim in enumerate(ledger["claims"]):
        with st.container(border=True):
            top_left, top_right = st.columns(
                [2.6, 1.4], gap="small", vertical_alignment="center"
            )
            with top_left:
                st.markdown(
                    f'<div class="claim-meta">{pill(claim)}'
                    f'<div class="claim-name">{_esc(claim_label(claim))}</div></div>',
                    unsafe_allow_html=True,
                )
            with top_right:
                st.markdown(
                    f'<div class="source-wrap"><span class="source-chip">'
                    f'{_esc(source_label(claim))}</span></div>',
                    unsafe_allow_html=True,
                )

            action_col, note_col = st.columns(
                [1.1, 1.9], gap="small", vertical_alignment="center"
            )
            with action_col:
                st.selectbox(
                    f"Action for {claim_label(claim)}",
                    ACTION_OPTIONS,
                    key=f"act_{index}",
                    label_visibility="collapsed",
                )
            with note_col:
                st.text_input(
                    f"Note for {claim_label(claim)}",
                    value=(claim.get("resolution") or {}).get("note", "") or "",
                    key=f"note_{index}",
                    label_visibility="collapsed",
                    placeholder="Note (required for Mark verified)",
                )

    if st.button("Apply claim actions"):
        if _has_unsaved_draft_edits(ledger):
            st.error("Unsaved draft edits — click Save draft edits first")
        else:
            applied = 0
            for index, claim_id in enumerate(claim_order):
                action = str(st.session_state[f"act_{index}"])
                if action.startswith("—"):
                    continue
                note = str(st.session_state[f"note_{index}"] or "").strip()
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
                _clear_widget_state(("act_", "note_"))
                refreshed = st.session_state.ledger
                unlocked, _ = evaluate_send_gate(refreshed, refreshed.get("sources", []))
                remaining = count_by_status(refreshed)["red"]
                st.session_state["apply_toast"] = (
                    "Send unlocked — ready to dispatch."
                    if unlocked
                    else f"{remaining} red claim(s) remain — Send still locked."
                )
                st.session_state["scroll_to_dispatch"] = True
                _bump_draft_nonce()
                st.rerun()

    st.markdown("---")
    if send_enabled:
        _render_send_button("quick_send")
    else:
        st.button("Send outreach", disabled=True, key="quick_send_disabled")
        st.caption("Resolve blocked claims above to unlock Send.")

# ------------------------------------------------------------------ dispatch
ledger = st.session_state.ledger
send_enabled, gate_reason = evaluate_send_gate(ledger, ledger.get("sources", []))
red_count = count_by_status(ledger)["red"]

with st.container(key="dispatch_bar"):
    st.markdown('<div id="dispatch-section"></div>', unsafe_allow_html=True)
    status_col, action_col = st.columns([4, 1], vertical_alignment="center")
    with status_col:
        if send_enabled:
            st.markdown(
                '<span class="status-pill verified">READY · SEND UNLOCKED</span>',
                unsafe_allow_html=True,
            )
            line = "Send outreach is ready."
            css_class = "dispatch-note"
        else:
            st.markdown(
                f'<span class="status-pill blocked">{red_count} BLOCKED · SEND LOCKED</span>',
                unsafe_allow_html=True,
            )
            line = blocker_line(ledger)
            css_class = "blocker"
        st.markdown(
            f'<div class="{css_class}">{_esc(line)}</div>', unsafe_allow_html=True
        )
        if st.session_state.get("sent"):
            st.caption("Dispatched. Wrote outbox.jsonl and evidence-pack.json.")
    with action_col:
        _render_send_button(None)

if st.session_state.get("scroll_to_dispatch"):
    if hasattr(st, "toast") and st.session_state.get("apply_toast"):
        st.toast(st.session_state["apply_toast"])
    st.components.v1.html(
        """
<script>
(function () {
  function doc() {
    try {
      return (window.parent && window.parent.document) ? window.parent.document : document;
    } catch (e) { return document; }
  }
  function find() {
    var d = doc();
    return d.getElementById('dispatch-section') || d.querySelector('.st-key-dispatch_bar');
  }
  function fire() {
    var node = find();
    if (!node) return;
    var bar = node.closest ? (node.closest('.st-key-dispatch_bar') || node) : node;
    if (node.scrollIntoView) node.scrollIntoView({ behavior: 'smooth', block: 'center' });
    if (bar.classList) bar.classList.add('dispatch-highlight');
    window.setTimeout(function () {
      if (bar.classList) bar.classList.remove('dispatch-highlight');
    }, 1200);
  }
  [100, 350, 700].forEach(function (ms) { window.setTimeout(fire, ms); });
})();
</script>
""",
        height=0,
        scrolling=False,
    )
    st.session_state["scroll_to_dispatch"] = False

# ------------------------------------------------------------------ evidence
with st.expander("Evidence & conflicts", expanded=False):
    for source in ledger.get("sources", []):
        st.markdown(
            '<div class="source-card">'
            f'<div class="source-title">{_esc(source.get("title", source.get("source_id", "Source")))} '
            f'<span class="source-chip">{_esc(SOURCE_LABELS.get(source.get("source_id"), "Source"))}</span></div>'
            f'<div class="source-text">{_esc(str(source.get("text", ""))[:260])}</div>'
            f'<div class="source-text">{_esc(source.get("url", ""))}</div>'
            "</div>",
            unsafe_allow_html=True,
        )
    for claim in ledger["claims"]:
        if claim.get("status") != "red" or claim.get("deleted"):
            continue
        sentence = next(
            (s for s in ledger["draft_sentences"] if s["sentence_id"] == claim["sentence_id"]),
            {},
        )
        draft_col, source_col = st.columns(2)
        with draft_col:
            st.markdown(
                '<div class="source-card"><div class="source-title">Draft says</div>'
                f'<div class="conflict">{_esc(sentence.get("text", ""))}</div></div>',
                unsafe_allow_html=True,
            )
        with source_col:
            st.markdown(
                '<div class="source-card"><div class="source-title">Source says</div>'
                f'<div class="conflict">{_esc(claim.get("source_span", "no span"))}</div></div>',
                unsafe_allow_html=True,
            )

# ------------------------------------------------------------------ proof panels
with st.expander("Before / after"):
    labels = {claim["claim_id"]: claim_label(claim) for claim in ledger["claims"]}
    before = {claim["claim_id"]: claim for claim in st.session_state.initial_ledger["claims"]}
    rows = [
        [
            _esc(labels.get(claim["claim_id"], "Claim")),
            pill(before[claim["claim_id"]]) if claim["claim_id"] in before else "—",
            pill(claim),
            _esc((claim.get("resolution") or {}).get("action", "—")),
        ]
        for claim in ledger["claims"]
    ]
    st.markdown(
        html_table(["Claim", "Before", "After", "Resolution"], rows),
        unsafe_allow_html=True,
    )

with st.expander("Audit trail"):
    rows = [
        [
            _esc(entry.get("ts", "")),
            _esc(entry.get("actor", "")),
            _esc(entry.get("action", "")),
            _esc(labels.get(entry.get("claim_id"), entry.get("claim_id", ""))),
            _esc(entry.get("before", "")),
            _esc(entry.get("after", "")),
            _esc(entry.get("note", "")),
        ]
        for entry in ledger.get("audit_trail", [])
    ]
    if rows:
        st.markdown(
            html_table(["When", "Actor", "Action", "Claim", "Before", "After", "Note"], rows),
            unsafe_allow_html=True,
        )
    else:
        st.caption("No human actions recorded yet.")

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
    st.markdown(
        '<div class="metric-card"><div class="metric-label">Demo replay</div>'
        '<div class="metric-value">&lt;1 ms</div><div class="metric-note">measured</div></div>',
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        '<div class="metric-card"><div class="metric-label">Human review</div>'
        '<div class="metric-value">~90 s</div><div class="metric-note">estimate</div></div>',
        unsafe_allow_html=True,
    )
st.caption("Target ≥80% less first-touch prep time; manual and review times are estimates.")
