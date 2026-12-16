---
name: demo-script
description: Produce a <=3:00 timestamped LedgerMail demo script with exact clicks, the required rejection path, architecture diagram and limitations close.
---

# Demo Script Generator

Produce `docs/DEMO_SCRIPT.md` with a total runtime <= 3:00.

## Required beats

1. 0:00-0:15 — Open app with no key. Show LedgerMail wordmark, tagline, lead context card,
   and status strip "7 sentences · 88 words · 2 blocked · Send locked".
2. 0:15-0:30 — Click "Run agent". Split view appears; Send locked with
   "Blocked by 2 claims".
3. 0:30-0:50 — Highlight `c2`: "Series B" cites a span saying "Series A" (red contradiction).
4. 0:50-1:05 — Highlight `c4`: "team doubled" inferred from a careers page (red inference).
5. 1:05-1:15 — Highlight `c5`: "SOC2 Q3 priority" (amber, non-blocking).
6. 1:15-1:40 — Set Action=`Delete sentence` on "Series B milestone", Note="source says Series A"; click "Apply claim actions".
   Set Action=`Soften to question` on "Team doubled"; click "Apply claim actions" again.
7. 1:40-1:50 — Show before/after states, gate unlocked, Send enabled.
8. 1:50-2:10 — Click Send. Show `outbox.jsonl` and `evidence-pack.json` paths.
9. 2:10-2:25 — Show time-saved callout with its ESTIMATED label.
10. 2:25-2:50 — Show `docs/ARCHITECTURE.md` mermaid diagram.
11. 2:50-3:00 — State limitations: entailment false positives/negatives, thin data,
    quota exhaustion falls back to fixtures, no real email sent.

## Recording checklist

Clean session (click "Run agent"), Demo workspace ready, no `.env` or keys on screen,
app already running, outbox/evidence pack cleared before recording.
