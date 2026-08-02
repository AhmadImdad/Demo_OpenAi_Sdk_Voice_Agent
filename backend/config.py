"""
Configuration module — loads and validates all environment variables.
Fails loudly with named missing vars. Never hardcode secrets.
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    """Get a required environment variable or exit with a clear error."""
    value = os.getenv(name)
    if not value:
        print(f"FATAL: Missing required environment variable: {name}", file=sys.stderr)
        print(f"       Copy .env.example to .env and fill in all values.", file=sys.stderr)
        sys.exit(1)
    return value


# --- Groq (STT + LLM) ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_STT_MODEL = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")
GROQ_LLM_MODEL = os.getenv("GROQ_LLM_MODEL", "llama-3.1-8b-instant")

GEMINI_API_KEY: str = _require("GEMINI_API_KEY")
GEMINI_LLM_MODEL = os.getenv("GEMINI_LLM_MODEL", "gemini-3.5-flash-lite")
GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"

# --- Deepgram (TTS) ---
DEEPGRAM_API_KEY: str = _require("DEEPGRAM_API_KEY")
DEEPGRAM_TTS_VOICE: str = os.getenv("DEEPGRAM_TTS_VOICE", "aura-2-apollo-en")

# --- Supabase ---
SUPABASE_URL: str = _require("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY: str = _require("SUPABASE_SERVICE_ROLE_KEY")

# --- Server ---
HOST: str = os.getenv("HOST", "0.0.0.0")
PORT: int = int(os.getenv("PORT", "8765"))

# --- OpenAI Agents SDK (disable tracing when using Groq) ---
os.environ["OPENAI_AGENTS_DISABLE_TRACING"] = "1"
