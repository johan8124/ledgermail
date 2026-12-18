# AI Disclosure — LedgerMail

## Runtime components and models

| Component / model | Provider | Role | Plan | Est. calls / run | Est. tokens / run |
|---|---|---|---|---:|---:|
| `openai/gpt-oss-120b` (configured by `GROQ_MODEL`) | Groq | Writer/draft+ledger via direct adapter by default; optional CrewAI Researcher/Scorer/Writer with `USE_CREWAI=1` | Free tier | 1 (direct) / 3 (CrewAI) | 1,085 / 1,267 / 1,091 MEASURED across 3 runs |
| `openai/gpt-oss-20b` | Groq | Fallback on 404 / `model_not_found` from the configured model | Free tier | 1 (only on fallback) | provider-reported MEASURED when used |
| Local validation (`validate_live_ledger`, `entailment_checker`) | Local (no provider) | Checks sentence mapping, source-id existence, span presence/length and protected tokens; **not** full semantic entailment. Human resolves red claims and reviews the rest. | Free / local | 0 (fixture) | 0 |
| CrewAI | Library (not a model) | Optional orchestration of Researcher -> Scorer -> Writer; disabled unless `USE_CREWAI=1` | Open source | n/a | n/a |
| Direct Groq chat-completions adapter | Groq | Default live transport; sends `User-Agent: LedgerMail/1.0` | Free tier | 1-2 | provider-reported usage MEASURED |
| Streamlit | Library (not a model) | UI with row cards for draft/claims and in-flow dispatch | Open source | n/a | n/a |
| Fixture replay | Local | All roles when no key or on any error | Free / local | 0 | 0 |
| OpenCode `opencode/hy4-flash-free` | AI coding assistant | Used during development to author source, tests and docs | Development tool, not runtime | n/a | n/a |

## Cost statement

No paid credits, paid API plans or paid model tiers are used at runtime. Fixture
mode makes zero model calls. The app runs with no key at all.

Key resolution lives in `config.py`: environment variables first, then `.env`
(loaded by python-dotenv with a fallback parser), then `st.secrets` for Streamlit
Community Cloud. Key values are never printed or logged. The app's first load always
opens the Demo workspace (Northstar) with 2 blocked and 1 review claim; live analysis is
opt-in. A real Groq run on the test lead produced 0 blocked / 1 review, and the fail-closed
gate blocks red claims in both modes. `DEMO_MODE=fixture` forces replay and disables
auto/live selection.

## Measurement status

The live path is **VERIFIED** with Groq `openai/gpt-oss-120b` via the direct adapter:
three successful runs, 1 call each, provider-reported tokens 1,085 / 1,267 / 1,091,
median wall clock 2.30 s. The model is configurable through `GROQ_MODEL` (default
`openai/gpt-oss-120b`); if it returns 404/`model_not_found`, the adapter retries
once with `openai/gpt-oss-20b` before falling back to fixtures with a visible banner
and an audit entry. Reasoning-model output is read only from `message.content`; an
empty content triggers one retry with higher `max_tokens`. Every Groq request sends
`User-Agent: LedgerMail/1.0`. Groq retired `llama-3.3-70b-versatile` on 2026-08-16;
`gpt-oss-120b` is its replacement. Figures without a provider response remain
**ESTIMATED**; fixture replay needs no network and makes zero model calls.

## Human authority

The Writer may propose claim statuses, but the deterministic Python gate controls
Send and requires human resolution of red claims. No model can dispatch email.
Editing a sentence after generation invalidates its claim (`needs_reaudit`, red) and
locks Send until a human re-audits it. Local validation verifies sentence mapping, source-span presence/length and
protected tokens (numbers, currencies, capitalized/acronym entities); it is **not**
full semantic entailment and does not catch negation or loose paraphrase. Send is
fail-closed: every red (blocked) claim must be resolved (delete, soften, attach valid
source, or mark verified with note). Amber and green claims do not hard-block Send;
the human is still expected to review all claims, and the UI instructs this, but only
red claims enforce the lock. Manual baseline and review times remain
**ESTIMATED** until stopwatch measurements are supplied (`scripts/manual_baseline.md`).
