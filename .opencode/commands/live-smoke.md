---
description: Run the live Groq free-tier smoke test when GROQ_API_KEY is available.
---

# /live-smoke

1. Check for `GROQ_API_KEY`. If absent, print exactly:
   "Live path NOT VERIFIED: no GROQ_API_KEY. Set a free Groq key, then re-run /live-smoke."
   Stop; do not claim the live path works.
2. With a key present, invoke the `live-smoke` skill and run its assertions against
   `run_pipeline(lead, mode="live")`.
3. Verify fallback behavior by monkeypatching an API error and a malformed JSON response;
   confirm a visible banner and an `audit_trail` fallback entry in each case.
4. Report calls/tokens estimate and update `docs/AI_DISCLOSURE.md` if the figures disagree.
5. Never print the key value.
