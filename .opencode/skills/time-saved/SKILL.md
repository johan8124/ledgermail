---
name: time-saved
description: Enforce time-saved claim integrity for LedgerMail — measure agent runs, define the manual baseline protocol, and label every number MEASURED or ESTIMATED.
---

# Time-Saved Integrity

## Agent measurement (automatable now)

Run three fixture-mode pipeline runs with `time.perf_counter()` around
`run_pipeline(load_fixture_payload()["lead"], mode="fixture")`. Record all three
seconds, compute the median, and write it into `docs/TIME_SAVED.md` labeled
**MEASURED (automated fixture pipeline only)**. Do not include model latency in
this number; fixture mode makes zero model calls.

## Manual baseline (requires a human)

Protocol: one human, the same fixture lead, a stopwatch, three independent
first-touch drafts under 140 words, record all three minutes and the median.
Until the user supplies those timings, the baseline stays **ESTIMATED**.

Human review time: time a reviewer from Claim Ledger open to Send, three runs,
median. Until measured, label **ESTIMATED**.

## Claim rule

```
reduction = (baseline_median - (agent_median + review_median)) / baseline_median
```

State >=80% only when all three inputs are MEASURED and the result is >=0.80.
Otherwise write "ESTIMATED; measured protocol pending". Keep `app.py`,
`README.md`, `docs/DEVPOST.md` and `docs/TIME_SAVED.md` consistent with this
decision. Never silently upgrade ESTIMATED to MEASURED.
