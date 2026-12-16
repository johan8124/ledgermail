---
name: release-hygiene
description: Scan LedgerMail for secrets and junk, remove stale duplicates, and verify gitignore coverage before submission.
---

# Release Hygiene

## Secret scan

Search every text file for `.env` contents, `secrets.toml`, `gsk_` values, `AIza`
values, bearer tokens, `api_key = "<literal>"` and password literals. Placeholder
strings in `.env.example` and documentation (`gsk_...`) are allowed; real-looking
values are not. Report each hit with file and line. Never print a secret value.

## Junk removal

- Compare `requirements.txt.txt` with `requirements.txt` and `data/fixtures.json.txt`
  with `data/fixtures.json`. If the `.txt` files contain no unique content, delete them.
  If they do, merge the unique content first, then delete.
- Clear generated `outbox.jsonl`, `evidence-pack.json`, `__pycache__/` and `.pytest_cache/`
  before submission.

## Gitignore verification

Confirm `.gitignore` covers: `.env`, `.env.*` (with `!.env.example`),
`.streamlit/secrets.toml`, `*.key`, `*.pem`, `credentials*.json`, `secrets*.json`,
`outbox.jsonl`, `evidence-pack.json`, `__pycache__/`, `.pytest_cache/`.
Add missing entries. Verify no runtime artifact is staged.
