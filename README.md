# LedgerMail

**An AI outreach agent that shows its receipts.**

> AI drafts the email. You audit the claims. Nothing unsourced leaves the building.

A founder's inbound lead becomes a personalized first-touch draft — but the email
cannot be dispatched until a human resolves every red claim in a **Claim Ledger**.
The drag-your-eyes-across-the-evidence moment is the product, not an afterthought.

## Judge quickstart

```bash
pip install -r requirements.txt
streamlit run app.py
```

No key needed: the Demo workspace opens by default. For the optional live free-tier path:
`GROQ_API_KEY=... streamlit run app.py`; model is configurable via `GROQ_MODEL`
(default `openai/gpt-oss-120b`). `DEMO_MODE=fixture` forces replay even with a key.
One-click path: open app -> Click **Run agent** -> Claim Ledger -> delete
the contradicted "Series B" claim -> soften the inference -> **Send**.

Docs: [architecture](docs/ARCHITECTURE.md) · [Devpost copy](docs/DEVPOST.md) ·
[demo script](docs/DEMO_SCRIPT.md) · [time saved](docs/TIME_SAVED.md) ·
[AI disclosure](docs/AI_DISCLOSURE.md) · [submission checklist](docs/SUBMISSION_CHECKLIST.md)

**Repo:** https://github.com/johan8124/ledgermail · **Live app:** https://ledgermail.streamlit.app

## Problem

Generic AI outreach tools produce fluent first touches that quietly invent funding
rounds, headcount and priorities. A founder who sends them risks credibility; a
founder who fact-checks each one spends ~22 minutes per lead. Neither is acceptable.

## Solution

1. Enrich the lead from supplied source snippets (synthetic in the demo).
2. Draft a <=140-word, hype-free, personalized first touch.
3. Build a Claim Ledger: one row per sentence, mapped to a source and a verbatim span.
4. Force a human decision on red claims (contradicted or inferred).
5. Gate dispatch on `count(red_claims) == 0 AND all_sentences_mapped == True`.
6. Write `outbox.jsonl` + `evidence-pack.json` — simulated, never real email.

## Architecture

```mermaid
flowchart LR
    F[data/fixtures.json] --> R[run_agent.run_pipeline]
    R -->|no key| X[Fixture replay]
    R -->|key present| C[Direct Groq chat completion<br/>draft + Claim Ledger JSON]
    C --> N[normalize_writer_output]
    N -->|error| X
    N --> V[Local validation: sentence mapping, span presence, protected tokens]
    V --> L[Claim Ledger]
    X --> L
    L --> U[app.py split view: Draft Composer | Claim Ledger]
    U --> H[Human resolution: delete / soften / attach / verify]
    H --> G{Fail-closed gate}
    G -->|locked| U
    G -->|open| D[outbox.jsonl + evidence-pack.json]
```

CrewAI agent/task definitions exist but are opt-in with `USE_CREWAI=1`; the default live
path is a single direct Groq call plus deterministic local checks, not an agent crew.

Full diagram and failure behavior: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit split view with row cards for draft/claims, in-flow quick + full dispatch, proof panels |
| `agents.py` | Optional CrewAI `Researcher`, `Scorer`, `Writer` definitions (`USE_CREWAI=1`) |
| `tasks.py` | Optional CrewAI tasks and shared Claim Ledger JSON normalization |
| `run_agent.py` | `run_pipeline(lead, mode="auto")`; live-first, fixture-fallback |
| `claim_ledger.py` | Validation, entailment, resolution actions, audit trail, send gate |
| `models.py` | Ledger constants, typed shapes, counters |
| `data/fixtures.json` | Synthetic lead, three sources, draft, claims, seeded defects, timings |
| `tests/` | TDD suites for gate and ledger mechanics |
| `docs/` | Architecture, AI disclosure, time-saved protocol, human judgment, responsible AI |

Runtime outputs (created on simulated send): `outbox.jsonl`, `evidence-pack.json`.

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

No key is needed. Fixture replay is the default and is deterministic.

### Fixture vs live mode

| Mode | How | Behavior |
|---|---|---|
| `fixture` (default without keys) | no env vars, or `DEMO_MODE=fixture` | Opens the Demo workspace (Northstar) from `data/fixtures.json` |
| `auto` | set `GROQ_API_KEY` | Runs the free-tier direct Groq adapter by default; set `USE_CREWAI=1` only for the optional CrewAI path. Local validation downgrades unsupported green spans and enforces sentence mapping; any error falls back to fixtures with a visible banner |
| `live` | UI selector "live (requires key)" | Forces live; still falls back safely on error |

The first load always opens the **Demo workspace (Northstar)** with 2 blocked and 1 review
claim, even when a key is configured; switch to `auto` or `live` explicitly and click
**Run agent**. Those blocked claims live in the demo workspace only: a real Groq run on
the test lead produced 0 blocked / 1 review. The fail-closed gate blocks claims in both modes.
Editing a draft sentence and clicking **Save draft edits** invalidates its claim (red,
`needs_reaudit`) and locks Send until the claim is deleted, softened into a real question,
given a re-checked source span, or verified with a note. **Apply claim actions** refuses
unsaved draft edits. Copy `.env.example` to `.env` and fill a free key to try live mode.
Never commit `.env`.

## 90-second demo script

| Time | Action | What judges see |
|---:|---|---|
| 0-10s | Open app | Title, tagline, badge, one instruction line: "Review every sentence. Red claims block Send." |
| 10-20s | Click "Run agent" | Draft composer left, Claim Ledger right, Send locked: "Blocked by 2 claims" |
| 20-35s | Highlight `c2` | "Series B" cites a source saying "Series A" — 🔴 contradiction |
| 35-45s | Highlight `c4` | "team doubled" inferred from a careers page — 🔴 inference |
| 45-55s | Highlight `c5` | "SOC2 Q3 priority" — 🟡 unsourced, non-blocking |
| 55-70s | Action `delete` on `c2`, note "source says Series A"; Action `soften` on `c4` | Before/after states change; audit trail appends two records |
| 70-78s | Gate unlocks | Send enabled; caption changes to zero red + all mapped |
| 78-88s | Click **Send** (simulated dispatch) | `outbox.jsonl` and `evidence-pack.json` written and named on screen |
| 88-90s | Time-saved callout | Measured fixture-pipeline median + ESTIMATED target label |
| +60s optional | Architecture diagram + limitation statement | `docs/ARCHITECTURE.md`, entailment false-positive caveat |

## Time saved

Automated fixture pipeline: **MEASURED** median 0.000993 s over 3 runs (pure Python,
no model calls). Manual baseline ~22 min and human review ~90 s are **ESTIMATED**;
~80% reduction is an **ESTIMATED target, not a measured claim**. See
[`docs/TIME_SAVED.md`](docs/TIME_SAVED.md) for the measurement protocol; the app labels
this on screen.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Thin data leads to invented facts | Three curated snippets; red/amber flags; "unknown" is allowed |
| LLM latency or no API key | Fixture replay default; live mode catches every exception and falls back |
| Hallucination reaches the prospect | Deterministic fail-closed gate; human must resolve red claims |
| Entailment checker wrong | Transparent rule function; four human overrides, each audited |
| Judge cannot see external assets | Everything is local files and one Streamlit page |

## Acceptance criteria summary

- **Workflow:** lead -> enrichment -> draft -> ledger -> gated simulated dispatch.
- **Draft:** <=140 words, no hype, personalized, every sentence mapped to a claim.
- **Defects:** exactly the seeded red contradiction, red inference and amber unsourced claim in fixtures.
- **Gate:** disabled for any red claim, unmapped sentence, parse failure, empty sources or index mismatch; amber never blocks.
- **Actions:** delete, soften, attach source + span, mark verified with note; each appends `{ts,actor,action,claim_id,before,after,note}`.
- **Demo:** one click to the ledger, visible instruction line, split view, locked Send, visible before/after and audit trail.
- **Safety:** no secrets, no real email, no scraping, no auth/billing/CRM write-back; `pytest` green.

## Eligibility note

Participants must follow the official hackathon rules: teams of 2–4 enrolled
higher-education students unless the organizer confirms otherwise in writing.
This repository does not assert or fabricate any team roster.

## Docs

- [Architecture](docs/ARCHITECTURE.md)
- [AI disclosure](docs/AI_DISCLOSURE.md)
- [Time saved protocol](docs/TIME_SAVED.md)
- [Human judgment](docs/HUMAN_JUDGMENT.md)
- [Responsible AI](docs/RESPONSIBLE_AI.md)
- [Deployment](DEPLOY.md)
