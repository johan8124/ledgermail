# Human Judgment — what the founder decides

## The agent does

- Reads the lead record and the three supplied source snippets.
- Produces a <=140-word personalized first-touch draft.
- Maps every sentence to a claim, a source id and a verbatim source span.
- Flags contradictions and inferences red, and stylistic/unsourced lines amber.
- Applies deterministic entailment checks and records every human action.

## The human decides

| Decision | Why it needs a person |
|---|---|
| Is "Series B" actually wrong, or is the source stale? | The cited page says "Series A"; only the founder knows whether a newer round happened off-record. |
| Is "team doubled" a reasonable inference or an overreach? | A careers page with 14 open roles does not state headcount; tolerance for inference is a judgment call. |
| Is "SOC2 is a Q3 priority" acceptable to assert? | The lead said they are drowning in evidence collection before a Q3 board update; priority is implied, not stated. |
| Delete, soften to a question, attach a source span, or verify with a note? | Each has different reputational risk and the note becomes part of the audit trail. |
| Send or keep working? | The gate is deterministic, but the threshold for "good enough" is human. |

## Why this is not a trivial approve click

A single "approve" button would let a contradiction ship. Here the reviewer must
trace each sentence to evidence, choose one of four materially different resolutions,
and supply a note for verification. Two red claims are seeded deliberately, so the
reviewer must do real work before the gate opens.

## Rejection path — the testable proof

1. Open the Claim Ledger. Row `c2` (sentence 1) reads "Northstar raised a Series B"
   and cites `site_scrape`, whose span says "Series A". Status: 🔴 red.
2. Set **Action** = `delete` and **Note** = `source says Series A`.
3. Click **Apply claim actions**.
4. The sentence is marked deleted, `c2` is excluded from the blocking count, an
   audit record is appended, and the red count drops from 2 to 1. `draft_text()`
   excludes deleted sentences, so "Series B" is absent from the final draft.
5. Soften `c4` (Action = `soften`) to clear the last red claim.
6. The gate opens; **Send** becomes enabled. The audit trail records the rejection
   with actor, before/after status and note.

This exact path is asserted by `tests/test_send_gate.py::test_delete_removes_claim_from_blocking_count`
and `tests/test_claim_ledger.py::test_soften_transition`.

## Edits invalidate audit decisions

Each sentence records `audited_text`. Saving a changed sentence sets its claim to red
with reason `needs_reaudit` and locks Send; applying actions while edits are unsaved is
refused. **Soften to question** now rewrites the assertion into a genuinely non-assertive
question (fixture `soften_text`, e.g. "Is your team growing right now?", or the generic
"Could you share more context on this point?"), updates the claim text and `audited_text`, and persists
the rewrite. **Attach source** re-checks the span; **Mark verified** requires a note and
records the current text as audited.

## Live output is locally validated

Live claims must map to a sentence and every green claim must cite a known source with
a span of sufficient length containing the claim's protected tokens. Unsupported greens
are downgraded to red with reason `unsupported_source_span`; missing mapping is a hard
error that falls back to fixtures. Local checks verify mapping, span presence/length and
tokens — they do not catch negation ("never raised a Series A") or loose paraphrase.
The curated Demo workspace seeds 2 red + 1 amber claims; live output varies. Send is
fail-closed on red claims only: every red claim must be deleted, softened, given a valid
source, or verified with a note. Amber and green do not hard-block, though the human is
expected to review all claims. Dispatch lives in an in-flow card plus a quick row under
the ledger, so gating is visible after resolving a claim.
