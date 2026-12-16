# LedgerMail — project rules

## Build, test, run

- Install: `pip install -r requirements.txt`
- Test: `python -m pytest tests -q`
- Streamlit smoke test: `AppTest.from_file("app.py").run()` must report 0 exceptions.
- Run: `streamlit run app.py` (fixture mode needs no key).
- Force offline replay: `DEMO_MODE=fixture`.
- Before submitting: `/verify-submission` then `/final-audit`.

## Non-negotiable rules

- No secrets. No paid models. Fixture fallback must never crash.
- Every timing claim must be labeled MEASURED or ESTIMATED.
- Eligibility: confirm the current Devpost rules (solo accepted per user); never invent team members.
- Never claim the live path works unless it was actually run with a free key.
- Never claim >=80% time saved unless measured numbers support it.

## Scope

- Do not redesign the product. Live-first with fixture fallback; fail-closed Claim Ledger gate.
- Simulated dispatch only: never add real email sending, auth, billing or CRM write-back.
