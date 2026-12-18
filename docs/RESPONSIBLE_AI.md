# Responsible AI — LedgerMail

## Data

- All fixture leads, companies, URLs and quotes are synthetic. `northstar.example`
  is a reserved example domain. No real person's name, email or private record is used.
- The demo path performs **no web or LinkedIn scraping**. Enrichment is three static
  snippets in `data/fixtures.json`. A live enrichment adapter would need separate
  authorization and terms-of-service review; none is shipped.
- No credentials are committed. `.env` is gitignored; `.env.example` contains blanks only.
- "Send" is simulated: it appends to `outbox.jsonl` and writes `evidence-pack.json`.
  No SMTP, SES or SendGrid integration exists, so no external message is ever sent.

## Known limitations

- The deterministic `entailment_checker` uses stage-number contradiction detection,
  doubling detection, priority detection and token overlap. It can produce false
  positives (paraphrases with low lexical overlap) and false negatives (shared words
  that do not actually entail the claim). It is an aid, not an authority.
- Thin-data leads produce thin drafts. The protocol is designed to say "unknown"
  rather than fill gaps with plausible-sounding facts.
- Live-model output can still be wrong. The Claim Ledger makes errors visible, but it
  cannot guarantee truth; the human resolves red claims and every action is audited.
  Local checks do not detect negation or loose paraphrase.
- Fixture mode is intentionally deterministic. It will replay the same seeded defects
  on every run, including after a human resolves them in a previous session; use
  "Run agent" to reset.
- The default live path is one direct Groq chat completion plus deterministic local
  checks, not a CrewAI crew (CrewAI is opt-in with `USE_CREWAI=1`). Local validation
  checks sentence mapping, source-span presence (case/whitespace normalized) and
  protected tokens (numbers, currencies, capitalized/acronym entities). It is **not**
  full semantic entailment and misses negation or loose paraphrase. Invented/unknown
  spans are downgraded to red. Send is fail-closed on red claims only; amber and green
  do not hard-block, though the human is expected to review all claims. The curated
  Demo workspace seeds 2 red + 1 amber defects; live output varies.
- Editing a sentence after it was audited invalidates its claim (`needs_reaudit`, red).
  Soften rewrites the assertion into a real question rather than merely appending a
  question mark. Unsaved edits block applying claim actions.
- Dispatch is an in-flow card plus a quick row under the ledger; no fixed overlay hides
  the button, and both send paths re-check the gate before writing artifacts.

## Bias and failure cases

- Personalization relies on company-stage and hiring signals. These can encode bias
  toward well-funded or fast-growing companies; the Scorer is instructed to lower
  scores when evidence is thin.
- A founder under time pressure may click through amber claims. Amber is non-blocking
  by design; the tradeoff is documented on screen and in the demo script.
- If a source snippet is stale, the checker may mark a true claim red. The resolution
  path "mark verified with note" exists for this case and is audited.

## Quota exhaustion

If a free-tier quota is exhausted, rate limited, or the model returns malformed JSON,
`run_pipeline` catches the exception, shows the error class in a visible banner,
appends it to `audit_trail` and `meta.fallback_events`, and replays fixtures. The demo
still completes and the gate still enforces the same rules. `DEMO_MODE=fixture`
guarantees this behavior even when a key is configured.
