# AI Disclosure — LedgerMail

## Runtime components and models

| Component / model | Provider | Role | Plan | Est. calls / run | Est. tokens / run |
|---|---|---|---|---:|---:|
| `llama-3.3-70b-versatile` | Groq | Researcher, Scorer, Writer; may propose entailment (final check is local) | Free tier | 3 | ~8,500 ESTIMATED |
| `gemini-2.0-flash` | Google | Optional adapter when only `GEMINI_API_KEY` is set | Free tier | 3 (optional path) | ~8,500 ESTIMATED |
| Deterministic `claim_ledger.entailment_checker` | Local (no provider) | Entailment helper for fixture mode and human "attach source" | Free / local | 0 (fixture) | 0 |
| CrewAI | Library (not a model) | Orchestration of Researcher -> Scorer -> Writer | Open source | n/a | n/a |
| Direct Groq chat-completions adapter | Groq | Contingency live transport when CrewAI is absent; same free model | Free tier | 1 | provider-reported tokens (MEASURED when reachable) |
| Streamlit | Library (not a model) | UI and `st.data_editor` ledger | Open source | n/a | n/a |
| Fixture replay | Local | All roles when no key or on any error | Free / local | 0 | 0 |
| OpenCode `opencode/hy4-flash-free` | AI coding assistant | Used during development to author source, tests and docs | Development tool, not runtime | n/a | n/a |

## Cost statement

No paid credits, paid API plans or paid model tiers are used at runtime. Fixture
mode makes zero model calls. The app runs with no key at all.

Key resolution lives in `config.py`: environment variables first, then `.env`
(loaded by python-dotenv with a fallback parser), then `st.secrets` for Streamlit
Community Cloud. Key values are never printed or logged.

## Measurement status

Call/token figures without a provider response are **ESTIMATED** from character
counts (`len(text) // 4`); the direct adapter records provider-reported usage when
the API answers. The live path remains **NOT VERIFIED**: a key is configured, but the
Groq endpoint returned HTTP 403 / Cloudflare error 1010 from this environment, so
no live response was obtained. `/live-smoke` is the exact verification procedure.
Fixture replay needs no network and makes zero model calls.

## Human authority

The Writer may propose claim statuses, but the deterministic Python gate controls
Send and requires human resolution of red claims. No model can dispatch email.
