# Demo Script — LedgerMail (target 2:50, hard limit 3:00)

## Recording checklist

- Click **Re-run agent** before recording so the Claim Ledger starts clean.
- Confirm active-mode badge reads "Curated demo" and model badge reads "Fixture replay (no key)"; first load is always curated even with a key. The 2 red + 1 amber seeded defects live in this scenario; a live Groq run on the test lead produced 0 red / 1 amber, but the gate blocks red claims in both modes. No `.env` or keys visible.
- Confirm Send is locked with "2 red claim(s) unresolved: c2, c4".
- Clear `outbox.jsonl` and `evidence-pack.json` before the take.
- App already running at `streamlit run app.py`.

## Script

| Time | Action | On-screen evidence |
|---|---|---|
| 0:00-0:15 | Open app | Title, tagline, badge "Fixture replay (no key)", line "Review every sentence. Red claims block Send." |
| 0:15-0:30 | Click **Re-run agent** | Split view: Draft Composer left, Claim Ledger right; Send locked with "2 red claim(s) unresolved: c2, c4" |
| 0:30-0:50 | Point at row `c2` (sentence 1): "Congrats on the Series B — that is a big milestone for Northstar." | Cited `site_scrape` span says "We raised a Series A led by Acme Ventures in 2024." — 🔴 contradiction |
| 0:50-1:05 | Point at row `c4` (sentence 3): "I also noticed your team doubled — that is a lot of new people to onboard." | `linkedin_profile` careers page only says "We are hiring... Open roles: 14." — 🔴 inference |
| 1:05-1:15 | Point at row `c5` (sentence 4): "Given SOC2 is a Q3 priority for you, I thought this would be timely." | `crm_notes` says "drowning in SOC2 evidence collection" and "Q3 board update" — 🟡 unsourced, non-blocking |
| 1:15-1:30 | Set `c2` Action=`delete`, Note=`source says Series A`; click **Apply ledger actions** | Sentence marked deleted, red count drops to 1, audit trail gains a record |
| 1:30-1:42 | Set `c4` Action=`soften`; click **Apply ledger actions** | Status becomes amber, zero red claims |
| 1:42-1:52 | Open **Before / after claim states** | c2 red -> deleted, c4 red -> amber |
| 1:52-2:00 | Show Dispatch area | Gate open, **Send** enabled |
| 2:00-2:15 | Click **Send** | Success message names `outbox.jsonl` and `evidence-pack.json` |
| 2:15-2:25 | Show time-saved callout | MEASURED pipeline median + ESTIMATED-target label |
| 2:25-2:42 | Show `docs/ARCHITECTURE.md` mermaid diagram | Lead -> sources -> agents -> ledger -> gate -> dispatch |
| 2:42-2:50 | Close with limitations | Entailment false positives/negatives; thin data; quota exhaustion falls back; no real email sent |

## Required rejection path

Delete the contradicted "Series B" claim (c2), then resolve the inference red claim
(c4) by softening it. The gate unlocks only after both. `Send` writes the two files;
the time-saved callout is labeled as estimated where applicable.
