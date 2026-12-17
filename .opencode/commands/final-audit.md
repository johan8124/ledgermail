---
description: Produce the final submission checklist with blockers listed first.
---

# /final-audit

1. Invoke the `submission-audit` skill; do not modify files during the audit.
2. Print a PASS/MISSING/NOT VERIFIED table for every artifact.
3. Print `BLOCKERS FIRST`:
   - Team eligibility: official rules require 2–4 enrolled higher-ed students unless organizer confirms otherwise in writing; never fabricate members.
   - Live Groq path verified? (only if actually run with a free key).
   - Deployment verified? (public Streamlit URL).
   - Demo video <=3:00 recorded and uploaded?
   - Public GitHub repo pushed?
   - Devpost page filled with the English content from `docs/DEVPOST.md`?
4. Then print the verified evidence: pytest result, AppTest result, fixture smoke result,
   secret scan result, timing labels.
5. Finish with the next three user actions only.
