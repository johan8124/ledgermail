# Demo Script — LedgerMail (target 2:50, hard limit 3:00)

## Recording checklist

- Click **Run agent** before recording so the Claim Ledger starts clean.
- Confirm the sidebar selection reads "Demo workspace (Northstar)" and the status strip reads "7 sentences · 88 words · 2 blocked · Send locked"; first load is always the Demo workspace even with a key. A live Groq run on the test lead produced 0 blocked / 1 review, but the gate blocks claims in both modes. No `.env` or keys visible.
- Confirm the blocker line reads "Blocked by 2 claims" with the Series B and team-doubled lines.
- Clear `outbox.jsonl` and `evidence-pack.json` before the take.
- App already running at `streamlit run app.py`.

## Script

| Time | Action | On-screen evidence |
|---|---|---|
| 0:00-0:15 | Open app | LedgerMail wordmark, tagline, lead context card, status strip "7 sentences · 88 words · 2 blocked · Send locked" |
| 0:15-0:30 | Click **Run agent** | Split view: Draft composer left, Claim Ledger right; Send locked with "Blocked by 2 claims" |
| 0:30-0:50 | Point at row `c2` (sentence 1): "Congrats on the Series B — that is a big milestone for Northstar." | Cited `site_scrape` span says "We raised a Series A led by Acme Ventures in 2024." — 🔴 contradiction |
| 0:50-1:05 | Point at row `c4` (sentence 3): "I also noticed your team doubled — that is a lot of new people to onboard." | `linkedin_profile` careers page only says "We are hiring... Open roles: 14." — 🔴 inference |
| 1:05-1:15 | Point at row `c5` (sentence 4): "Given SOC2 is a Q3 priority for you, I thought this would be timely." | `crm_notes` says "drowning in SOC2 evidence collection" and "Q3 board update" — 🟡 unsourced, non-blocking |
| 1:15-1:30 | Set the "Series B milestone" row Action=`Delete sentence`, Note=`source says Series A`; click **Apply claim actions** | Sentence marked dropped, blocked count drops to 1, audit trail gains a record |
| 1:30-1:42 | Set the "Team doubled" row Action=`Soften to question`; click **Apply claim actions** | Sentence is rewritten to "Is your team growing right now?", status becomes REVIEW, zero blocked claims |
| 1:42-1:52 | Open **Before / after claim states** | c2 red -> deleted, c4 red -> amber |
| 1:52-2:00 | Show the quick Send row under the ledger, then the full in-flow Dispatch card | Gate open; both **Send outreach** buttons enabled; Evidence is collapsed below Dispatch |
| 2:00-2:15 | Click **Send** | Success message names `outbox.jsonl` and `evidence-pack.json` |
| 2:15-2:25 | Show time-saved callout | MEASURED pipeline median + ESTIMATED-target label |
| 2:25-2:42 | Show `docs/ARCHITECTURE.md` mermaid diagram | Lead -> sources -> agents -> ledger -> gate -> dispatch |
| 2:42-2:50 | Close with limitations | Entailment false positives/negatives; thin data; quota exhaustion falls back; no real email sent |

## Required rejection path

Delete the contradicted "Series B milestone" claim, then resolve the inferred "Team
doubled" claim by softening it. The gate unlocks only after both. **Send outreach**
writes the two files;
the time-saved callout is labeled as estimated where applicable.
