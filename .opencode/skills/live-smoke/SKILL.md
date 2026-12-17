---
name: live-smoke
description: Verify the default direct Groq free-tier live path end to end; stop honestly if no key is configured.
---

# Live Smoke Test

## Gate

Check `GROQ_API_KEY`. If absent, STOP and tell the user exactly:

> Set a free Groq key in the environment (`GROQ_API_KEY=gsk_...`) or in `.env`, then re-run `/live-smoke`. Fixture mode remains available with no key.

Do not fabricate a live result. Do not print the key value.

## Procedure

1. Import `run_agent` and call `run_pipeline(load_fixture_payload()["lead"], mode="live")`.
2. Assert:
   - `meta["mode"] == "live"` and badge names the configured `GROQ_MODEL` (default `groq/openai/gpt-oss-120b`).
   - `meta["calls"] > 0`, `meta["estimated_tokens"] > 0`.
   - Draft word count <= 140 and every non-deleted sentence has a claim.
   - The three seeded defects appear: `c2` red contradicted, `c4` red inferred, `c5` amber unsourced.
   - `evaluate_send_gate` is disabled before resolution and enabled after deleting `c2` and softening `c4`.
3. Failure injection (use monkeypatch or a deliberately bad key/JSON):
   - API error -> fixture replay, `meta["banner"]` contains the error class, `audit_trail` gains a `fallback` entry.
   - Malformed JSON -> same fallback behavior.
   - Missing sentence mapping -> `evaluate_send_gate` returns disabled with a hard error mentioning mismatch/unmapped.
4. Report calls/tokens estimate and whether `docs/AI_DISCLOSURE.md` figures still match.

## Output

PASS/FAIL per assertion. If any assertion fails, name the exact file and function to fix.
