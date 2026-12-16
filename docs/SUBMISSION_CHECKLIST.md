# Submission Checklist — LedgerMail

## Blockers (resolve before submitting)

- **Team eligibility:** Solo participation is accepted for this submission per user-confirmed Devpost rules. No teammates are claimed or invented.
- **Live key tested:** NOT VERIFIED — no `GROQ_API_KEY` available. `/live-smoke` needs a free Groq key.
- **Deployment tested:** NOT VERIFIED — no public Streamlit URL. See `DEPLOY.md`.
- **Demo video:** NOT VERIFIED — `docs/DEMO_SCRIPT.md` exists; <=3:00 recording not uploaded.
- **Public repo pushed:** HUMAN REQUIRED — local repo initialized on `main` with a clean, secret-free commit; `gh` CLI unavailable, so remote creation/push needs user credentials.
- **Credential exposure:** a real-looking key was found in `.env.example` and removed; history was rebuilt. Rotate that key if it was ever active.
- **Devpost page:** NOT VERIFIED — paste content from `docs/DEVPOST.md` and fill the three link placeholders.

## Artifact table

| Artifact | Status | Evidence |
|---|---|---|
| English project page content | PASS | `docs/DEVPOST.md` |
| Public repo | IN PROGRESS | local git repo + commit ready; remote/push blocked above |
| Free test path | PASS | `README.md`, `.env.example`, fixture mode default |
| Architecture diagram | PASS | `docs/ARCHITECTURE.md` mermaid + text diagram |
| AI disclosure | PASS | `docs/AI_DISCLOSURE.md` |
| Time-saved report | PASS | `docs/TIME_SAVED.md` (MEASURED / ESTIMATED labels) |
| Human judgment section | PASS | `docs/HUMAN_JUDGMENT.md` |
| Responsible AI section | PASS | `docs/RESPONSIBLE_AI.md` |
| Demo video <=3:00 | MISSING | script ready, video not recorded |
| No secrets | PASS | secret scan in `/verify-submission`; `.gitignore` covers `.env`, secrets, runtime artifacts |
| OpenCode-native harness | PASS | `AGENTS.md`, `.opencode/skills/*`, `.opencode/commands/*` |
| Tests | PASS | `python -m pytest tests -q` |
| Streamlit AppTest | PASS | `AppTest.from_file("app.py").run()` -> 0 exceptions |

## Verification commands

`/verify-submission`, then `/final-audit`. An untested item is NOT VERIFIED, not PASS.
