"""Settings and constants for MyNQ AI.

Secrets are read from the .env file (never hard-code them here).
"""

import os

from dotenv import load_dotenv

# Read the .env file in the project folder into environment variables.
load_dotenv()

# ---- Secrets (from .env) ----
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ASTRA_DB_API_ENDPOINT = os.getenv("ASTRA_DB_API_ENDPOINT", "")
ASTRA_DB_APPLICATION_TOKEN = os.getenv("ASTRA_DB_APPLICATION_TOKEN", "")
ASTRA_DB_COLLECTION = os.getenv("ASTRA_DB_COLLECTION", "documents_multi")

# ---- Sign-in with a username and password (our own accounts) ----
# ENABLE_LOGIN=true in .env switches it on. Accounts are kept in an Astra DB collection (so they are the same
# on every computer). If SIGNUP_CODE is set, creating an account needs that code - hand it only to people you invite.
ENABLE_LOGIN = os.getenv("ENABLE_LOGIN", "").strip().lower() in {"1", "true", "yes", "on"}
SIGNUP_CODE = os.getenv("SIGNUP_CODE", "").strip()
USERS_COLLECTION = "mynq_users"
MAX_FAILED_LOGINS = 5          # wrong passwords in a row before the account is locked for a while
LOCK_MINUTES = 10

# ---- Sign-in (Google login) - optional, only if .streamlit/secrets.toml has an [auth] section ----
# Login is switched on only when .streamlit/secrets.toml has an [auth] section (see GOOGLE_LOGIN_SETUP.md).
# Optional allow-list: if ALLOWED_EMAILS is set (comma separated), only these Gmail addresses may use the app.
ALLOWED_EMAILS = [e.strip().lower() for e in os.getenv("ALLOWED_EMAILS", "").split(",") if e.strip()]

# ---- Groq chat models (checked against Groq's live model list) ----
# The first one is the default. Update this list if Groq retires a model.
GROQ_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
]
DEFAULT_MODEL = GROQ_MODELS[0]

# ---- "Ask about me" bot (ask_me.py) ----
PROFILE_OWNER = "Sanid Mahmud"             # whose assistant it is (used in the page and the prompt)
PROFILE_COLLECTION = "ask_me_profile"      # its own collection, separate from your private documents
PROFILE_MODEL = "openai/gpt-oss-120b"      # the bigger model: fewer invented facts about a real person
PROFILE_MAX_QUESTIONS = 20                 # per browser session, so strangers cannot use up your free quota
PROFILE_MAX_CHARS = 300                    # longest question accepted

# ---- RAG settings ----
# Multilingual model (Bangla + English). Vectors from a different model are NOT
# compatible, so each embedding model must use its own Astra DB collection.
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
EMBEDDING_DOC_PREFIX = "passage: "
EMBEDDING_QUERY_PREFIX = "query: "
EMBEDDING_DIMENSION = 384
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
TOP_K = 4
HISTORY_MESSAGES = 6

# Names of the required secrets, used to report what is missing.
REQUIRED_SECRETS = {
    "GROQ_API_KEY": GROQ_API_KEY,
    "ASTRA_DB_API_ENDPOINT": ASTRA_DB_API_ENDPOINT,
    "ASTRA_DB_APPLICATION_TOKEN": ASTRA_DB_APPLICATION_TOKEN,
}


def missing_secrets() -> list[str]:
    """Return the names of required secrets that are empty in .env."""
    return [name for name, value in REQUIRED_SECRETS.items() if not value]
