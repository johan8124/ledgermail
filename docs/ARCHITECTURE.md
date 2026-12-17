# Architecture — LedgerMail

```mermaid
flowchart LR
    A[Synthetic lead<br/>data/fixtures.json] --> B[Enrichment sources<br/>site_scrape / careers page / CRM note]
    B --> C[run_pipeline<br/>auto: live if free key, else fixture]
    C -->|key present| D[CrewAI Crew]
    D --> D1[Researcher<br/>verbatim spans]
    D1 --> D2[Scorer<br/>0-100 fit]
    D2 --> D3[Writer<br/>draft + Claim Ledger JSON]
    D3 --> E[normalize_writer_output<br/>schema + sentence mapping]
    E -->|API error / bad JSON / mismatch| F
    C -->|no key or DEMO_MODE=fixture| F[Fixture replay<br/>pre-annotated ledger]
    E --> G[Claim Ledger<br/>green / amber / red]
    F --> G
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
lead fixture -> enrichment sources -> Researcher -> Scorer -> Writer
             -> Claim Ledger -> human gate -> simulated Send
             -> outbox.jsonl + evidence-pack.json
```

## Layers

| Layer | Module | Responsibility |
|---|---|---|
| Data | `data/fixtures.json` | Lead, three sources, draft, seeded defects, timings, expected gate states |
| Orchestration | `run_agent.py` | Mode selection, call/token counters, never-crash fallback |
| Agents | `agents.py` | CrewAI Researcher, Scorer, Writer |
| Tasks | `tasks.py` | Task prompts and Claim Ledger JSON normalization |
| Ledger | `claim_ledger.py`, `models.py` | Validation, entailment, actions, audit trail, send gate |
| UI | `app.py` | Split view, editable ledger, gate caption, simulated dispatch, proof panels |

## Failure behavior

Any live-mode exception (API error, rate limit, context overflow, malformed JSON,
sentence-index mismatch) is caught, shown as a banner with the error class, appended to
`audit_trail` and `meta.fallback_events`, and replaced by fixture replay. The demo
never crashes on a missing key. No PNG renderer was assumed; the mermaid and text
diagram above are the architecture artifact.
