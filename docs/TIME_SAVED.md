# Time Saved — measurement status

## Label legend

- **MEASURED** — captured by an automated or human timed run recorded here.
- **ESTIMATED** — reasoned projection; not timed.
- **NOT MEASURED** — no data exists.

## Before/after table

| Stage | Label | Value | Evidence |
|---|---|---|---|
| Manual first-touch prep baseline | ESTIMATED | ~22 min | target; no human stopwatch timings supplied |
| Fixture replay (not live model runtime) | MEASURED | median **0.000993 s** | 3 runs: 0.001364 s, 0.000993 s, 0.000834 s; `time.perf_counter()` around `run_pipeline({}, "fixture")`; zero model calls |
| Live agent wall-clock runtime | NOT MEASURED | — | `/live-smoke` attempted with a configured key; Groq returned HTTP 403 / Cloudflare 1010, so no live response was obtained |
| Streamlit render + human reading | NOT MEASURED | — | UI timing not instrumented |
| Human Claim Ledger review | ESTIMATED | ~90 s | not timed with a human reviewer |
| Reduction vs baseline | ESTIMATED TARGET | >=80% target | **Not claimed as measured.** Formula cannot be evaluated until baseline and review are measured; live runtime also unknown |

The only measured number above covers the pure fixture-data pipeline. It excludes
Streamlit rendering, live model latency and human review, so it must not be used
alone to claim an end-to-end speedup.

## Manual baseline protocol (to produce MEASURED baseline)

1. One human, the same `data/fixtures.json` lead and three sources.
2. Write a personalized first-touch email under 140 words, citing every factual claim.
3. Stopwatch from reading the lead to final draft; repeat 3 times.
4. Record all three minute values and the median in this file with the **MEASURED** label.

## Review protocol (to produce MEASURED review time)

1. Time a reviewer from opening the Claim Ledger to clicking Send.
2. Require the explicit rejection path: delete the contradicted "Series B" claim,
   then soften the inferred "team doubled" claim.
3. Repeat 3 times; record all values and the median with the **MEASURED** label.

## Reduction rule

```
reduction = (baseline_median_minutes - (agent_median_minutes + review_median_minutes))
            / baseline_median_minutes
```

State >=80% only when all three inputs are MEASURED and the result is >=0.80.
Until then, every user-facing copy must read "estimated; measured protocol pending".
`app.py`, `README.md` and `docs/DEVPOST.md` follow this rule.
