"""The front (home) page: what MyNQ AI is, then a button that opens the chat.

show_landing() draws the page and returns True when the user clicks "Start chat".
"""

import streamlit as st

from src import accounts, config
from src.auth import sign_out
from src.background3d import show_3d_background
from src.errors import friendly_error

# This page has no sidebar, so we hide it (and its open/close button) while the page is shown.
HIDE_SIDEBAR = """
<style>
[data-testid="stSidebar"], [data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"] { display: none; }
</style>
"""


def _password_forms(container) -> None:
    """Sign-in and create-account forms (our own accounts). On success the page reruns signed in."""
    sign_in, create = container.tabs(["Sign in", "Create account"])

    with sign_in:
        with st.form("signin_form"):
            username = st.text_input("Username", key="si_user")
            password = st.text_input("Password", type="password", key="si_pass")
            go = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if go:
            try:
                account, message = accounts.login(username, password)
            except Exception as err:
                account, message = None, friendly_error(err)
            if account:
                st.session_state.account = account
                st.rerun()
            st.error(message)

    with create:
        with st.form("signup_form"):
            name = st.text_input("Your name", key="su_name")
            username = st.text_input("Choose a username", key="su_user", help="3-30 letters, numbers, . - _")
            password = st.text_input("Choose a password (8+ characters)", type="password", key="su_pass")
            again = st.text_input("Repeat the password", type="password", key="su_pass2")
            code = st.text_input("Invitation code", type="password", key="su_code") if config.SIGNUP_CODE else ""
            go = st.form_submit_button("Create account", type="primary", use_container_width=True)
        if go:
            if password != again:
                st.error("The two passwords are not the same.")
            else:
                try:
                    ok, message = accounts.register(username, name, password, code)
                except Exception as err:
                    ok, message = False, friendly_error(err)
                (st.success if ok else st.error)(message)
    container.caption("Your chats and documents belong to your account only. There is no e-mail check, so keep your password safe.")


def show_landing(user: dict | None = None, allowed: bool = True, mode: str = "off") -> bool:
    """Draw the home page. Returns True when "Start chat" was clicked.

    user: None means login is on and nobody is signed in (the sign-in form or button is shown);
          otherwise the signed-in user (or the local user when login is off).
    allowed: False when the signed-in Google account is not on the allow-list.
    mode: "off", "password" or "google" (which kind of sign-in to show).
    """
    st.markdown(HIDE_SIDEBAR, unsafe_allow_html=True)
    show_3d_background()

    # ---- hero ----
    st.markdown(
        """
        <div class="hero">
          <span class="dot" style="left:8%;  animation-duration:7s;   animation-delay:0s"></span>
          <span class="dot g" style="left:18%; animation-duration:9s;   animation-delay:1.5s"></span>
          <span class="dot" style="left:30%; animation-duration:6.5s; animation-delay:3s"></span>
          <span class="dot g" style="left:42%; animation-duration:8s;   animation-delay:0.8s"></span>
          <span class="dot" style="left:58%; animation-duration:7.5s; animation-delay:2.2s"></span>
          <span class="dot g" style="left:70%; animation-duration:9.5s; animation-delay:0.3s"></span>
          <span class="dot" style="left:82%; animation-duration:6.8s; animation-delay:3.6s"></span>
          <span class="dot g" style="left:92%; animation-duration:8.4s; animation-delay:1.1s"></span>
          <div class="orb-scene" aria-hidden="true">
            <div class="orb"><div class="ring r1"></div><div class="ring r2"></div><div class="ring r3"></div><div class="core"></div></div>
          </div>
          <div class="hero-title">MyNQ AI</div>
          <div class="hero-tag">My Query &mdash; ask your own documents, ask the world</div>
          <div class="hero-bn">আপনার ডকুমেন্টকে প্রশ্ন করুন, সোর্সসহ উত্তর পান</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- the one big button: sign in, or start ----
    _, middle, _ = st.columns([1, 2, 1])
    start = False
    can_start = user is not None and allowed
    if user is None:
        if mode == "google":
            if middle.button("🔐  Sign in with Google", type="primary", use_container_width=True, key="login_btn"):
                st.login()
            middle.caption("Sign in so you get your own chats and your own documents. Nobody else can see them.")
        else:
            _password_forms(middle)
    elif not allowed:
        middle.warning(f"{user['email']} does not have access to this app. Ask the owner to add you.")
        if middle.button("Log out", use_container_width=True, key="logout_denied"):
            sign_out()
    else:
        start = middle.button("Start chat  →", type="primary", use_container_width=True, key="start_chat_top")
        if not user["local"]:
            middle.caption(f"Signed in as {user['name']}")
            if middle.button("Log out", use_container_width=True, key="logout_home"):
                sign_out()

    # ---- what it is ----
    st.markdown(
        """
        <div class="land-section">
          MyNQ AI is a chat app with two workspaces. Upload your PDF or text files and it answers
          <b>only from them</b>, with sources &mdash; or switch to a normal AI chat that can search the web.
          If the answer is not in your documents, it says so instead of making something up.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- the two workspaces ----
    left, right = st.columns(2)
    left.markdown(
        """
        <div class="land-card land-blue">
          <div class="land-card-title">📚 Documents</div>
          <ul>
            <li>Upload PDF or TXT files</li>
            <li>Answers come only from your files</li>
            <li>Every answer shows its sources</li>
            <li>Says &ldquo;not found&rdquo; instead of guessing</li>
          </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
    right.markdown(
        """
        <div class="land-card land-green">
          <div class="land-card-title">💬 Chat</div>
          <ul>
            <li>A normal AI chat for anything</li>
            <li>Web search with sources (can be switched off)</li>
            <li>Writes, explains, helps with code</li>
            <li>Bangla and English</li>
          </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- how it works ----
    st.markdown('<div class="land-heading">How it works</div>', unsafe_allow_html=True)
    s1, s2, s3 = st.columns(3)
    s1.markdown('<div class="land-step"><b>1 · Add</b><br>Upload your documents. They are cut into small pieces and stored.</div>', unsafe_allow_html=True)
    s2.markdown('<div class="land-step"><b>2 · Ask</b><br>Your question finds the pieces closest in meaning.</div>', unsafe_allow_html=True)
    s3.markdown('<div class="land-step"><b>3 · Answer</b><br>The AI reads only those pieces and answers, with sources.</div>', unsafe_allow_html=True)

    # ---- good to know ----
    st.markdown('<div class="land-heading">Good to know</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="land-chips">
          <span>Bangla + English</span><span>Answers appear word by word</span>
          <span>Chats are saved on your computer</span><span>Built with Streamlit, LangGraph, Groq, Astra DB</span>
        </div>
        <div class="land-note">
          With Web search on, your question text is sent to DuckDuckGo. With voice input, your recording is sent to Groq.
          When sign-in is on, your chats and documents belong to your own account only.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---- the button again at the bottom, for people who scrolled ----
    start_bottom = False
    if can_start:
        _, middle2, _ = st.columns([1, 2, 1])
        start_bottom = middle2.button("Start chat  →", type="primary", use_container_width=True, key="start_chat_bottom")

    return bool(start or start_bottom)
