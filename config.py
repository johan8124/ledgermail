"""Resolve configuration from environment, .env, and Streamlit Cloud secrets.

Fixture mode needs none of these. Live mode accepts a free Groq or Gemini key from
any of the three sources, with environment variables taking precedence.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load_dotenv() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(path, override=False)
        return
    except ImportError:
        pass
    # Minimal fallback so fixture mode still works without python-dotenv installed.
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


def get_secret(name: str, default: str = "") -> str:
    value = os.getenv(name, "")
    if value:
        return value
    try:
        import streamlit as st

        value = st.secrets.get(name, "")
    except Exception:
        value = ""
    return str(value).strip() if value else default


DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


def groq_model() -> str:
    return get_secret("GROQ_MODEL", DEFAULT_GROQ_MODEL)


def has_live_key() -> bool:
    return bool(get_secret("GROQ_API_KEY") or get_secret("GEMINI_API_KEY"))
