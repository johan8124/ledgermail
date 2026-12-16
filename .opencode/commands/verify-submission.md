---
description: Run the full LedgerMail verification suite and list exact remaining blockers.
---

# /verify-submission

Run from `C:\Users\DELL\founder-agent-hackathon`. Report PASS/FAIL per step.

1. Unit tests:
   `python -m pytest tests -q`
2. Streamlit AppTest:
   `python -c "from streamlit.testing.v1 import AppTest; at=AppTest.from_file('app.py', default_timeout=30).run(); print('APP_EXCEPTIONS', len(at.exception))"`
   PASS only when `APP_EXCEPTIONS 0`.
3. Fixture-mode smoke run:
   `python -c "from run_agent import run_pipeline; from claim_ledger import evaluate_send_gate; from models import word_count; l=run_pipeline({}, 'fixture'); print(l['meta']['mode'], word_count(l), evaluate_send_gate(l, l['sources']))"`
   PASS when mode is `fixture`, words <= 140, and the gate is disabled with 2 red claims.
4. Secret scan:
   `python -c "from pathlib import Path; import re; pat=re.compile(r'gsk_[A-Za-z0-9]{10,}|AIza[A-Za-z0-9_-]{10,}|BEGIN (RSA |EC )?PRIVATE KEY'); hits=[(str(p),i) for p in Path('.').rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts and '.pytest_cache' not in p.parts for i,l in enumerate(p.read_text(errors='ignore').splitlines(),1) if pat.search(l)]; print('SECRET_HITS', len(hits))"`
   Also verify no tracked `.env` or `.streamlit/secrets.toml` exists.
5. Artifact existence: `README.md`, `DEPLOY.md`, `docs/DEVPOST.md`, `docs/ARCHITECTURE.md`, `docs/AI_DISCLOSURE.md`, `docs/TIME_SAVED.md`, `docs/HUMAN_JUDGMENT.md`, `docs/RESPONSIBLE_AI.md`, `docs/DEMO_SCRIPT.md`, `docs/SUBMISSION_CHECKLIST.md`, `.env.example`, `.gitignore`.

Print a PASS/FAIL table, then `REMAINING BLOCKERS` with exact items (team eligibility, live key, deployment, video, repo push, Devpost page).
