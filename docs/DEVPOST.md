# LedgerMail

**Tagline:** AI drafts the email. You audit the claims. Nothing unsourced leaves the building.

**Links:** Repository: https://github.com/johan8124/ledgermail · Deployed app: https://ledgermail.streamlit.app · Demo video: `VIDEO_TODO — record <=3:00 demo, upload to YouTube/Vimeo, paste URL here`

## Problem

Founders send hundreds of first touches. Generic AI tools write fluent emails that
quietly invent funding rounds, headcount and priorities. Fact-checking each draft by
hand takes roughly 22 minutes per lead (ESTIMATED baseline). Shipping the unchecked
draft risks credibility with exactly the people you want to impress.

## Solution

LedgerMail turns one inbound lead into a personalized first touch **and a Claim Ledger**:
a table mapping every sentence to the source span that supports it. Bright red claims
are contradictions or inferences; amber claims are unsourced but allowed. The Send
button stays locked until the human resolves every red claim.

## How it works

1. Read a synthetic lead and three source snippets (site scrape, careers page, CRM note).
2. A direct Groq chat completion produces a <=140-word draft and a Claim Ledger JSON;
   deterministic local checks then verify sentence mapping, source span and protected tokens.
3. A deterministic fail-closed gate checks `red claims == 0` and `all sentences mapped`.
4. The human deletes, softens, attaches a source span, or verifies with a note. Every
   action is appended to an audit trail.
5. Clicking Send simulates dispatch: `outbox.jsonl` and `evidence-pack.json` are written.

First load always opens the Demo workspace (Northstar) with 2 blocked and 1 review
claim — no API key, no network, no latency risk. Live analysis is opt-in via the sidebar.
A real Groq run on the test lead produced 0 blocked / 1 review; the fail-closed gate
blocks claims in both modes.

## Demo summary and human checkpoint

The 90-second core shows the blocked claims: "Series B" against a cited "Series A"
(red contradiction), "team doubled" inferred from a careers page (red inference), and
"SOC2 Q3 priority" (amber unsourced). The founder deletes the contradicted sentence,
softens the inference to a question, watches the gate unlock, and clicks Send. Full
timestamped script: `docs/DEMO_SCRIPT.md`.

## Architecture

Fixture lead -> three enrichment sources -> direct Groq chat completion -> normalize ->
local mapping/span/token validation -> Claim Ledger -> human resolution -> fail-closed
gate -> simulated Send -> outbox + evidence pack. CrewAI Researcher/Scorer/Writer is
opt-in via `USE_CREWAI=1`. Diagram: `docs/ARCHITECTURE.md`.

## AI disclosure

Groq `openai/gpt-oss-120b` (free tier, configured by `GROQ_MODEL`) via a direct chat
completion is the default live path. Deterministic local checks verify mapping, span
presence/length and protected tokens; they are not full semantic entailment and miss
negation or loose paraphrase. Send is fail-closed on red (blocked) claims only; amber
and green do not hard-block, though the human is expected to review all claims. CrewAI
Researcher/Scorer/Writer definitions are opt-in with `USE_CREWAI=1`. Groq retired Llama 3.3 70B on 2026-08-16; gpt-oss-120b is its
replacement. Streamlit is the UI. OpenCode `opencode/hy4-flash-free` was the AI coding
assistant used during development. No paid plans are used at runtime. Verified
calls/tokens are in `docs/AI_DISCLOSURE.md`.

## Time saved

Fixture replay: **MEASURED** median 0.000993 s across 3 runs (pure Python). Live Groq
`openai/gpt-oss-120b`: **MEASURED** median 2.30 s across 3 runs, 1 call each, 1,085 /
1,267 / 1,091 provider-reported tokens. Manual baseline ~22 min and human review ~90 s
are **ESTIMATED**; ≥80% reduction is an **ESTIMATED target, measured protocol pending**.
See `docs/TIME_SAVED.md`.

## Human judgment

The agent proposes; the founder disposes. A single approve button would let a
contradiction ship, so the reviewer must choose one of four materially different
resolutions and record why. Details and the rejection proof: `docs/HUMAN_JUDGMENT.md`.

## Responsible AI and limitations

Synthetic fixture data only, no real PII, no scraping in the demo path, no real email
sent. The deterministic entailment checker can produce false positives and negatives;
thin-data leads stay thin; free-tier quota exhaustion falls back to fixtures with a
visible banner. Full detail: `docs/RESPONSIBLE_AI.md`.

## Free test path / setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

Runs with no key in fixture mode. For the live free-tier path, set `GROQ_API_KEY`;
set `DEMO_MODE=fixture` to force replay. Full steps: `DEPLOY.md`.

## Copy-paste submission block

```text
LedgerMail — AI drafts the email. You audit the claims. Nothing unsourced leaves the building.

Problem: AI first touches invent funding rounds, headcount and priorities. Manual
fact-checking takes ~22 minutes per lead (ESTIMATED baseline).

Solution: One inbound lead becomes a personalized <=140-word draft plus a Claim Ledger
mapping every sentence to a source span. Red claims (contradictions/inferences) block
Send; amber claims (unsourced) are visible but non-blocking.

How it works: direct free-tier Groq openai/gpt-oss-120b chat completion -> local
mapping/span/token validation -> Claim Ledger -> human resolution (delete/soften/attach/verify) ->
fail-closed gate (red == 0 AND all sentences mapped) -> simulated Send writing
outbox.jsonl + evidence-pack.json. The Demo workspace needs no key.

Demo: 90-second core showing blocked claims: "Series B" vs cited "Series A" (blocked),
"team doubled" inferred from a careers page (red), "SOC2 Q3 priority" (amber).
Founder deletes the contradicted claim and softens the inference; gate unlocks.

Human checkpoint: The agent proposes; the founder disposes. A single approve button
would let a contradiction ship, so each red claim needs a material decision and a
recorded audit note.

Architecture: lead fixture -> enrichment sources -> direct Groq chat completion ->
local mapping/span/token validation -> Claim Ledger -> human gate -> simulated dispatch
-> outbox + evidence pack (CrewAI optional via USE_CREWAI=1).

AI disclosure: Groq openai/gpt-oss-120b free tier, 1 direct call, 1,085/1,267/1,091
MEASURED tokens across 3 runs. Local checks verify mapping, span presence/length and
protected tokens; not full semantic entailment (no negation/paraphrase detection).
Send is fail-closed on red claims; amber/green do not hard-block, though the human is
expected to review all claims. CrewAI Researcher/Scorer/Writer is opt-in via USE_CREWAI=1.
Streamlit = UI. OpenCode
(opencode/hy4-flash-free) was the AI coding assistant. No paid plans at runtime.

Time saved: Fixture replay MEASURED median 0.000993 s; live Groq MEASURED median 2.30 s
over 3 runs. Manual ~22 min and review ~90 s ESTIMATED. >=80% reduction is an ESTIMATED
target; measured protocol pending.

Human judgment & responsible AI: Synthetic data only, no PII, no scraping, no real email.
Entailment checker can be wrong; thin-data leads stay thin; quota exhaustion falls back
to fixtures with a visible banner.

Test path: pip install -r requirements.txt && streamlit run app.py (fixture mode, no key).
DEMO_MODE=fixture forces replay.

Repo: https://github.com/johan8124/ledgermail
Deployed app: https://ledgermail.streamlit.app
Video: VIDEO_TODO — human must paste the recorded URL here
```
