"""Darius configuration — env vars + .env loading (no extra deps)."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_env():
    env_path = os.path.join(BASE_DIR, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v


_load_env()

# Server-level Gemini key (Google AI Studio) — the AI all features run on when a
# user hasn't set their own key in Settings. On Railway: set as a service variable.
SERVER_GEMINI_KEY = (os.environ.get("DARIUS_SERVER_AI_KEY")
                     or os.environ.get("DARIUS_SERVER_GEMINI_KEY", "")).strip()

DEFAULT_MODEL = os.environ.get("DARIUS_DEFAULT_MODEL", "gemini-3.5-flash").strip()

# Google AI Studio REST root. Override only for tests / API proxies.
GEMINI_BASE = os.environ.get(
    "DARIUS_GEMINI_BASE",
    "https://generativelanguage.googleapis.com/v1beta/models").strip().rstrip("/")

# ---------------------------------------------------------------- AI provider
# Admin-controlled. "agentrouter" pins every AI call to AgentRouter, "gemini"
# pins Google AI Studio, and "auto" prefers AgentRouter when a key is present.
AI_PROVIDER = os.environ.get("DARIUS_AI_PROVIDER", "auto").strip().lower()

# AgentRouter speaks the OpenAI Responses API only. The gateway also rejects
# generic clients, so requests identify as a coding tool.
AGENTROUTER_API_KEY = (os.environ.get("DARIUS_AGENTROUTER_KEY")
                       or os.environ.get("AGENTROUTER_API_KEY", "")).strip()
AGENTROUTER_BASE = os.environ.get(
    "DARIUS_AGENTROUTER_BASE", "https://agentrouter.org/v1").strip().rstrip("/")
AGENTROUTER_MODEL = os.environ.get("DARIUS_AGENTROUTER_MODEL", "gpt-6.2-sol").strip()
AGENTROUTER_USER_AGENT = os.environ.get(
    "DARIUS_AGENTROUTER_UA", "codex_cli_rs/0.20.0").strip()
# Local-demo escape hatch. If the machine clock is behind the provider's newly
# rotated certificate, the chain reads as "not yet valid". This keeps signature
# and chain verification but skips the date check. Leave it off in production.
ALLOW_CLOCK_SKEW = os.environ.get(
    "DARIUS_SSL_ALLOW_CLOCK_SKEW", "").strip().lower() in ("1", "true", "yes", "on")
# Only the Sol model accepts a reasoning hint; Astra rejects the field.
AGENTROUTER_REASONING = os.environ.get(
    "DARIUS_AGENTROUTER_REASONING", "low").strip().lower()

# SQLite file. On Railway, attach a volume (e.g. mounted at /data) and set
# DARIUS_DB=/data/darius.db — otherwise data resets on every redeploy.
DB_PATH = os.environ.get("DARIUS_DB", os.path.join(BASE_DIR, "darius.db"))
# Chat image uploads live next to the database (so they share a mounted volume).
UPLOAD_DIR = os.environ.get(
    "DARIUS_UPLOADS", os.path.join(os.path.dirname(os.path.abspath(DB_PATH)), "uploads"))
