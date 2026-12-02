"""Who is using the app? Three modes, chosen by configuration:

  off       (default)  no login. One local user, nothing filtered - the app works as it always did.
  password  ENABLE_LOGIN=true in .env: our own accounts (username + password, see src/accounts.py).
  google    an [auth] section in .streamlit/secrets.toml: Streamlit's built-in "Sign in with Google".
            (optional; see GOOGLE_LOGIN_SETUP.md. If both are configured, Google wins.)

When login is on, every person gets their own chats and their own documents and cannot see anybody else's.
The user key is a hash (never the name or e-mail itself); it tags the person's documents ("owner") and names
their chat file.
"""

import hashlib

import streamlit as st

from src import config

LOCAL_KEY = "local"
GOOGLE_REQUIRED = ("client_id", "client_secret", "redirect_uri", "cookie_secret", "server_metadata_url")


def google_configured() -> bool:
    """True when .streamlit/secrets.toml contains a complete [auth] section."""
    try:
        section = st.secrets.get("auth")
        return bool(section) and all(section.get(k) for k in GOOGLE_REQUIRED)
    except Exception:  # no secrets file at all
        return False


def login_mode() -> str:
    """"google", "password" or "off"."""
    if google_configured():
        return "google"
    return "password" if config.ENABLE_LOGIN else "off"


def user_key(email: str) -> str:
    """A short, stable, non-reversible id for an e-mail address (Google sign-in)."""
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:16]


def current_user() -> dict | None:
    """Who is using the app?

    None  = login is on and nobody is signed in.
    Else a dict: provider ("local" / "password" / "google"), name, email, username, picture, key, local.
    """
    mode = login_mode()
    if mode == "off":
        return {"provider": "local", "email": "", "username": "", "name": "Local user",
                "picture": "", "key": LOCAL_KEY, "local": True}

    if mode == "password":
        acc = st.session_state.get("account")
        if not acc:
            return None
        return {"provider": "password", "email": "", "username": acc["username"], "name": acc["name"],
                "picture": "", "key": acc["key"], "local": False}

    # google
    if not st.user.get("is_logged_in", False):
        return None
    email = str(st.user.get("email") or "").strip().lower()
    if not email or st.user.get("email_verified") is False:
        return None
    return {"provider": "google", "email": email, "username": "", "name": str(st.user.get("name") or email),
            "picture": str(st.user.get("picture") or ""), "key": user_key(email), "local": False}


def is_allowed(user: dict) -> bool:
    """Google users may be limited by ALLOWED_EMAILS. Password accounts are limited by SIGNUP_CODE instead."""
    if user["provider"] != "google" or not config.ALLOWED_EMAILS:
        return True
    return user["email"] in config.ALLOWED_EMAILS


def owner_of(user: dict) -> str | None:
    """The owner tag for this user's documents. None = local mode (no tagging, no filtering)."""
    return None if user["local"] else user["key"]


def sign_out() -> None:
    """Sign the current person out."""
    if login_mode() == "google":
        st.logout()
    else:
        st.session_state.pop("account", None)
        st.session_state.started = False
        st.rerun()
