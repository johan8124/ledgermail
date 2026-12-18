# Architecture — LedgerMail

```mermaid
flowchart LR
    A[Synthetic lead<br/>data/fixtures.json] --> B[Enrichment sources<br/>site_scrape / careers page / CRM note]
    B --> C[run_pipeline<br/>auto: live if free key, else fixture]
    C -->|key present| D[Direct Groq chat completion<br/>draft + Claim Ledger JSON]
    D --> E[normalize_writer_output<br/>schema + sentence mapping]
    E --> V[Local validation<br/>mapping, source span, protected tokens]
    E -->|API error / bad JSON / mismatch| F
    V -->|unsupported green| R[downgrade to red]
    C -->|no key or DEMO_MODE=fixture| F[Fixture replay<br/>pre-annotated ledger]
    R --> G[Claim Ledger<br/>green / amber / red]
    V --> G
    F --> G
    O[Optional USE_CREWAI=1<br/>CrewAI Researcher/Scorer/Writer] -.-> E
    G --> H[Streamlit split view<br/>Draft Composer | Claim Ledger<br/>row cards + in-flow dispatch]
    H --> I[Human gate<br/>delete / soften / attach / verify]
    I --> J{Fail-closed gate<br/>red == 0 AND all mapped}
    J -->|locked| H
    J -->|open| K[Simulated Send]
    K --> L[outbox.jsonl]
    K --> M[evidence-pack.json]
    I -.->|audit trail| M
```

## Text diagram

```
lead fixture -> enrichment sources -> direct Groq chat completion -> normalize
             -> local mapping/span/token validation -> Claim Ledger
             -> human gate -> simulated Send -> outbox.jsonl + evidence-pack.json

Optional: USE_CREWAI=1 swaps the direct call for CrewAI Researcher -> Scorer -> Writer.
```

## Layers

| Layer | Module | Responsibility |
|---|---|---|
| Data | `data/fixtures.json` | Lead, three sources, draft, seeded defects, timings, expected gate states |
| Orchestration | `run_agent.py` | Mode selection, call/token counters, never-crash fallback |
| Agents | `agents.py` | Optional CrewAI Researcher, Scorer, Writer definitions (`USE_CREWAI=1`) |
| Tasks | `tasks.py` | Optional CrewAI task prompts and shared Claim Ledger JSON normalization |
| Ledger | `claim_ledger.py`, `models.py` | Mapping/span/protected-token validation, edit invalidation, actions, audit trail, send gate |
| UI | `app.py` | Split view, editable ledger, gate caption, simulated dispatch, proof panels |

## Failure behavior

Any live-mode exception (API error, rate limit, context overflow, malformed JSON,
sentence-index mismatch) is caught, shown as a banner with the error class, appended to
`audit_trail` and `meta.fallback_events`, and replaced by fixture replay. The demo
never crashes on a missing key. No PNG renderer was assumed; the mermaid and text
diagram above are the architecture artifact.

Local validation verifies sentence mapping, source span presence/length and protected
tokens; it is **not** full semantic entailment and does not catch negation or loose
paraphrase. Send is fail-closed: every red (blocked) claim must be resolved (delete,
soften, attach a valid source, or mark verified with note). Amber and green claims do
not hard-block Send. The human is still expected to review all claims, and the UI says
so, but only red claims enforce the lock.
