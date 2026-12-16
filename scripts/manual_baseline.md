# Manual Baseline Protocol — fill this in to make the claim MEASURED

Do not use these numbers in the app until a human has timed the runs and pasted the
medians into `docs/TIME_SAVED.md` with the **MEASURED** label.

## Setup

- Lead: the synthetic `lead` object in `data/fixtures.json` (Maya Chen, Northstar Security).
- Sources: the three `sources` entries in the same file.
- Task: write a personalized first-touch email under 140 words, no hype, with every
  factual claim traceable to a source. Use any tool except LedgerMail's draft output.
- Timer: a stopwatch started when you first see the lead and stopped when the draft is final.

## Baseline runs (human, manual)

| Run | Minutes | Notes |
|---|---:|---|
| 1 | ___ | |
| 2 | ___ | |
| 3 | ___ | |
| **Median** | ___ | fill after 3 runs |

## Review runs (human acting as reviewer in LedgerMail)

Start the stopwatch when the Claim Ledger opens; stop after clicking **Send**.
The run must include deleting the contradicted `c2` ("Series B") and resolving the
inferred `c4` ("team doubled").

| Run | Seconds | Notes |
|---|---:|---|
| 1 | ___ | |
| 2 | ___ | |
| 3 | ___ | |
| **Median** | ___ | fill after 3 runs |

## Reduction calculation

```
reduction = (baseline_median_minutes - review_median_minutes / 60)
            / baseline_median_minutes
```

Live agent runtime is NOT MEASURED without `/live-smoke`; fixture replay is instant and
must not be substituted for live model time. Only after the baseline and review medians
above are filled, and a live runtime is measured if you intend to make an end-to-end
claim, may the >=80% figure be labeled MEASURED.
