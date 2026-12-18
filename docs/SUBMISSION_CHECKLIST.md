# Submission Checklist — LedgerMail

## Blockers (resolve before submitting)

- **Team eligibility:** Rules require 2–4 enrolled students; solo needs written organizer confirmation. No teammates are claimed or invented.
- **Live key tested:** VERIFIED — free Groq key drove `openai/gpt-oss-120b` through the direct adapter; local validation enforced mapping and source spans.
- **Deployment tested:** VERIFIED — https://ledgermail.streamlit.app (see `DEPLOY.md`).
- **Demo video:** VIDEO_TODO — `docs/DEMO_SCRIPT.md` exists; human must record <=3:00 demo, upload and paste URL into `docs/DEVPOST.md`.
- **Public repo pushed:** VERIFIED — https://github.com/johan8124/ledgermail on `main`.
- **Credential exposure:** a real-looking key previously found in `.env.example` was removed and history rebuilt. Current key lives only in untracked `.env`; rotate the exposed key if it was ever active.
- **Devpost page:** NOT VERIFIED — paste `docs/DEVPOST.md`; repo/app URLs are filled, video URL remains a placeholder.

## Artifact table

| Artifact | Status | Evidence |
|---|---|---|
| English project page content | PASS | `docs/DEVPOST.md` |
| Public repo | PASS | https://github.com/johan8124/ledgermail |
| Live Groq path | PASS | direct Groq `openai/gpt-oss-120b`, 1 call, local validation passed |
| Deployment | PASS | https://ledgermail.streamlit.app |
| Free test path | PASS | `README.md`, `.env.example`, fixture mode default |
| Architecture diagram | PASS | `docs/ARCHITECTURE.md` mermaid + text diagram |
| AI disclosure | PASS | `docs/AI_DISCLOSURE.md` |
| Time-saved report | PASS | `docs/TIME_SAVED.md` (MEASURED / ESTIMATED labels) |
| Human judgment section | PASS | `docs/HUMAN_JUDGMENT.md` |
| Responsible AI section | PASS | `docs/RESPONSIBLE_AI.md` |
| Demo video <=3:00 | VIDEO_TODO | script ready; human records, uploads and pastes URL |
| No secrets | PASS | secret scan in `/verify-submission`; `.gitignore` covers `.env`, secrets, runtime artifacts |
| OpenCode-native harness | PASS | `AGENTS.md`, `.opencode/skills/*`, `.opencode/commands/*` |
| Tests | PASS | `python -m pytest tests -q` |
| Streamlit AppTest | PASS | `AppTest.from_file("app.py").run()` -> 0 exceptions |

## Verification commands

`/verify-submission`, then `/final-audit`. An untested item is NOT VERIFIED, not PASS.
