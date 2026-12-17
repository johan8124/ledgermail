# Deploy — Streamlit Community Cloud

Status: **VERIFIED** — live app at https://ledgermail.streamlit.app (Streamlit
Community Cloud), sourced from https://github.com/johan8124/ledgermail. The steps
below describe the configuration used; fresh-venv install remains NOT VERIFIED.

## Steps

1. Push this folder to GitHub (`main` branch, `app.py` at the repository root): https://github.com/johan8124/ledgermail.
2. Sign in at <https://share.streamlit.io> with GitHub.
3. **Create app** -> **Deploy a public app from GitHub**.
4. Select repo `ledgermail`, branch `main`, main file `app.py`, Python 3.11+.
5. Advanced settings -> Secrets -> optionally add:
   ```toml
   GROQ_API_KEY = "gsk_..."
   GROQ_MODEL = "openai/gpt-oss-120b"
   DEMO_MODE = "auto"
   ```
   Template: `.streamlit/secrets.toml.example`. Never commit the real `secrets.toml`.
6. Click **Deploy**. First boot installs `requirements.txt`. With no key the app still works in fixture mode.

## Judge without a key

No secrets required. With both keys absent, the app opens the Demo workspace (Northstar)
automatically. The full Claim Ledger,
rejection path, gate and simulated dispatch work offline. Set `DEMO_MODE=fixture` to
force this even when a key is configured.

## Local run

```bash
pip install -r requirements.txt
streamlit run app.py
```

On any live-mode error the app shows a banner and falls back to fixtures, so a quota
exhaustion cannot break the demo.

## Install-time note

A fresh-venv install was **NOT VERIFIED** here (`pip install -r requirements.txt`
exceeded the wait window). Fixture mode needs only Streamlit and pandas; all live
imports are lazy, so the offline demo works even when CrewAI cannot be installed.
The live path uses CrewAI when available and a direct Groq chat-completions adapter
otherwise. Install CrewAI only for live verification; judges without a key should
use fixture mode.
