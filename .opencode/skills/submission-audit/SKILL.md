---
name: submission-audit
description: Compare the LedgerMail repo against the required HETIC Devpost artifacts and output a PASS/MISSING table with blockers first.
---

# Submission Audit

Compare the repo against the required artifact list. Do not modify files.

## Checks

| Artifact | Where to look | PASS condition |
|---|---|---|
| English project page content | `docs/DEVPOST.md` | File exists, English, has name/tagline, problem, solution, how it works, demo, architecture, AI disclosure, time saved, human judgment, responsible AI, free test path, placeholder links |
| Public repo | `git remote -v`, `git status` | A GitHub remote exists and work is pushed; otherwise MISSING |
| Free test path | `README.md`, `.env.example` | Commands run with no key; fixture mode default |
| Architecture diagram | `docs/ARCHITECTURE.md` | Mermaid diagram covers lead -> sources -> agents -> ledger -> human gate -> dispatch |
| AI disclosure | `docs/AI_DISCLOSURE.md` | Model/provider/role/plan/calls/tokens table; OpenCode assistant declared; no paid runtime plans |
| Time-saved report | `docs/TIME_SAVED.md` | Every number labeled MEASURED or ESTIMATED; baseline protocol present |
| Human judgment section | `docs/HUMAN_JUDGMENT.md` | Agent vs human, rejection path, gate formula |
| Responsible AI section | `docs/RESPONSIBLE_AI.md` | Synthetic data, no scraping, limitations, bias, fallback |
| Demo video <=3:00 | `docs/DEMO_SCRIPT.md` + answer to "video uploaded?" | Script <=3:00 and user confirms upload; otherwise MISSING |
| No secrets | secret scan | No `.env`, `secrets.toml`, `gsk_`/`AIza` values or tokens anywhere |

## Output

Print a PASS/MISSING table, then a `BLOCKERS` section listing every MISSING item.
Never mark a blocker PASS on assumption; an untested item is NOT VERIFIED, not PASS.
