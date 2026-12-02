"""Custom CSS: a "soft 3D" (neumorphism) look.

Idea: every surface has the same base color. Depth comes only from two shadows
(a dark one bottom-right, a light one top-left):
  - raised  = looks like it is pushed out of the page (cards, buttons, bubbles)
  - inset   = looks like it is pressed into the page (input box, active chat, switch)

Streamlit has no setting for this, so we inject a <style> block.
We only use stable `data-testid` selectors, so small Streamlit updates should not break it.
"""

import streamlit as st

CSS = """
<style>
:root {
    --bg: #2B2F36;
    --dark: #1D2025;
    --light: #393E48;
    --accent: #8B83FF;
    --raised: 6px 6px 14px var(--dark), -6px -6px 14px var(--light);
    --raised-sm: 4px 4px 9px var(--dark), -4px -4px 9px var(--light);
    --inset: inset 4px 4px 9px var(--dark), inset -4px -4px 9px var(--light);
    --side: #262A31;
}

/* ---- hide Streamlit chrome ---- */
/* NOTE: do NOT hide [data-testid="stToolbar"] itself - the button that re-opens a closed sidebar lives inside it.
   Hide only the things we do not want (menu, deploy button, status). */
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stMainMenu"], [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"],
.stDeployButton { visibility: hidden; height: 0; }
/* The (now empty) header bar sits on top of the page and would swallow clicks on our top bar.
   Let clicks pass through it, but keep the sidebar open/close button working. */
header[data-testid="stHeader"] { background: transparent; pointer-events: none; }
header[data-testid="stHeader"] button,
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"] { pointer-events: auto; }

/* ---- sidebar open / close button, always visible and easy to hit (like Claude's) ----
   Streamlit shows the close button only while the mouse is over the sidebar; we keep it visible. */
button[aria-label="Collapse sidebar"], [data-testid="stExpandSidebarButton"] {
    visibility: visible !important; opacity: 1 !important; pointer-events: auto !important;
    width: 40px !important; height: 40px !important; border-radius: 12px !important;
    background: var(--bg) !important; color: var(--accent) !important; box-shadow: var(--raised-sm) !important;
    display: inline-flex !important; align-items: center; justify-content: center;
    transition: box-shadow .15s ease, transform .15s ease;
}
button[aria-label="Collapse sidebar"]:hover, [data-testid="stExpandSidebarButton"]:hover {
    transform: translateY(-1px); box-shadow: var(--raised) !important;
}
/* when the sidebar is closed, the open button floats at the top-left of the page */
[data-testid="stExpandSidebarButton"] { position: fixed !important; top: 12px; left: 14px; z-index: 1000; }

/* ---- page + centered reading column ---- */
[data-testid="stApp"] { background: var(--bg); }
[data-testid="stMainBlockContainer"], .block-container {
    max-width: 780px; padding-top: 3.5rem; padding-bottom: 7rem;
}

/* ---- sidebar: slightly darker plate with an inner edge ---- */
[data-testid="stSidebar"] { background: var(--side, #262A31); box-shadow: inset -6px 0 12px rgba(0,0,0,0.25); border: none; }

/* ---- all buttons: raised, press = inset ---- */
.stButton button {
    background: var(--bg); border: none; border-radius: 14px; color: #E6E8EC;
    box-shadow: var(--raised-sm); transition: box-shadow .15s ease, transform .15s ease;
}
.stButton button:hover { transform: translateY(-1px); box-shadow: var(--raised); }
.stButton button:active { transform: translateY(0); box-shadow: var(--inset); }

/* sidebar chat list: left-aligned text */
[data-testid="stSidebar"] .stButton button { justify-content: flex-start; text-align: left; padding: 0.5rem 0.8rem; }
[data-testid="stSidebar"] .stButton button > div,
[data-testid="stSidebar"] .stButton button [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] .stButton button p { justify-content: flex-start; text-align: left; width: 100%; }
/* the open chat looks pressed in, with an accent label */
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
    background: var(--bg); box-shadow: var(--inset); color: var(--accent);
}

/* ---- top bar: model picker (inset) and mode switch (raised / pressed) ---- */
[data-baseweb="select"] > div, [data-baseweb="select"] > div > div {
    background: var(--bg) !important; border: none !important; border-radius: 14px;
}
[data-baseweb="select"] > div { box-shadow: var(--inset) !important; }
button[aria-checked] {
    background: var(--bg); border: none; box-shadow: var(--raised-sm); border-radius: 14px;
    transition: box-shadow .15s ease;
}
button[aria-checked="true"] { box-shadow: var(--inset); color: var(--accent); }
[data-testid="stButtonGroup"] { gap: 10px; }

/* ---- the Documents / Chat switch: each box always keeps its OWN color ----
   Documents = blue, Chat = green (the open one turns white). */
[data-testid="stSidebar"] button[aria-checked]:first-child { color: #6EB1FF !important; }
[data-testid="stSidebar"] button[aria-checked]:last-child  { color: #4FE3B2 !important; }
/* the clicked box turns white (its label gets a darker shade of its own color so it stays readable) */
[data-testid="stSidebar"] button[aria-checked="true"]:first-child {
    background: #FFFFFF !important; color: #1B5FC4 !important; box-shadow: var(--raised-sm), 0 0 14px rgba(110, 177, 255, 0.55) !important;
}
[data-testid="stSidebar"] button[aria-checked="true"]:last-child {
    background: #FFFFFF !important; color: #0E7A55 !important; box-shadow: var(--raised-sm), 0 0 14px rgba(79, 227, 178, 0.55) !important;
}
[data-testid="stSidebar"] button[aria-checked="true"] p { font-weight: 600; }
[data-testid="stSidebar"] button[aria-checked="false"]:first-child { box-shadow: var(--raised-sm), 0 0 0 1px rgba(110,177,255,0.35) !important; }
[data-testid="stSidebar"] button[aria-checked="false"]:last-child  { box-shadow: var(--raised-sm), 0 0 0 1px rgba(79,227,178,0.35) !important; }

/* ---- chat messages ---- */
[data-testid="stChatMessageAvatarUser"],
[data-testid="stChatMessageAvatarAssistant"] { display: none; }
[data-testid="stChatMessage"] { background: transparent; padding: 0.55rem 0; gap: 0; }

/* user message: raised bubble on the right */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"])
[data-testid="stChatMessageContent"] {
    background: var(--bg); border-radius: 22px; padding: 0.7rem 1.2rem; box-shadow: var(--raised-sm);
    max-width: 80%; width: fit-content; flex: 0 1 auto; margin: 0 0 0 auto !important;
}
/* assistant message: pressed-in panel, full width */
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"])
[data-testid="stChatMessageContent"] {
    width: 100%; line-height: 1.65; background: var(--bg); border-radius: 22px;
    padding: 0.9rem 1.3rem; box-shadow: var(--inset);
}

/* ---- message box: deep inset pill ---- */
[data-testid="stChatInput"] {
    background: var(--bg); border: none; border-radius: 28px; box-shadow: var(--inset);
}
[data-testid="stChatInput"] textarea { background: transparent; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: var(--bg); }

/* ---- sources, knowledge-base expanders: raised ---- */
[data-testid="stExpander"] {
    background: var(--bg); border: none; border-radius: 16px; box-shadow: var(--raised-sm);
}
[data-testid="stExpander"] details { border: none; }

/* ---- upload dropzone: pressed in ---- */
[data-testid="stFileUploaderDropzone"] {
    background: var(--bg); border: none; border-radius: 14px; box-shadow: var(--inset);
}

/* ---- suggested follow-up questions: slim raised chips, left aligned ---- */
[data-testid="stMain"] [class*="st-key-fu_"] button {
    min-height: 2.6rem; justify-content: flex-start; text-align: left; border-radius: 14px;
    animation: fadeUp 0.5s ease both; color: var(--accent);
}
[data-testid="stMain"] [class*="st-key-fu_"] button p { white-space: normal; text-align: left; }

/* ---- workspace badge in the top bar: a small pressed-in pill with the accent color ---- */
.mode-badge {
    display: inline-block; padding: 0.55rem 1rem; border-radius: 14px; background: var(--bg);
    box-shadow: var(--inset); color: var(--accent); font-size: 0.9rem; white-space: nowrap;
}

/* the hidden 1px helper iframe that starts the 3D background: make it invisible */
[data-testid="stIFrame"], iframe[title="st.iframe"] { height: 0 !important; min-height: 0 !important; border: 0 !important; opacity: 0; position: absolute; width: 0 !important; }
[data-testid="stElementContainer"]:has(> iframe), [data-testid="stElementContainer"]:has([data-testid="stIFrame"]) { height: 0 !important; margin: 0 !important; overflow: hidden; }

/* ================= ANIMATIONS ================= */
/* slow drifting color glow behind every page (blue + green = the two workspaces) */
[data-testid="stApp"] { isolation: isolate; }
[data-testid="stApp"]::before {
    content: ""; position: fixed; inset: -15%; z-index: -1; pointer-events: none;
    background:
        radial-gradient(520px circle at 18% 22%, rgba(110, 177, 255, 0.16), transparent 60%),
        radial-gradient(560px circle at 82% 72%, rgba(79, 227, 178, 0.14), transparent 60%);
    animation: drift 18s ease-in-out infinite alternate;
}
@keyframes drift { from { transform: translate(0, 0) scale(1); } to { transform: translate(5%, -4%) scale(1.12); } }
@keyframes fadeUp { from { opacity: 0; transform: translateY(26px); } to { opacity: 1; transform: translateY(0); } }
@keyframes pop { from { opacity: 0; transform: scale(0.94); } to { opacity: 1; transform: scale(1); } }
@keyframes spin3d { from { transform: rotateX(-22deg) rotateY(0deg); } to { transform: rotateX(-22deg) rotateY(360deg); } }
@keyframes pulse { 0%, 100% { transform: scale(0.9); opacity: 0.85; } 50% { transform: scale(1.12); opacity: 1; } }
@keyframes shine { to { background-position: 200% center; } }
@keyframes rise {
    0% { transform: translateY(0) scale(0.6); opacity: 0; }
    15% { opacity: 0.9; }
    100% { transform: translateY(-280px) scale(1.2); opacity: 0; }
}
@keyframes glow {
    0%, 100% { box-shadow: var(--raised), 0 0 14px rgba(110, 177, 255, 0.35); }
    50% { box-shadow: var(--raised), 0 0 34px rgba(110, 177, 255, 0.95); }
}
[data-testid="stChatMessage"] { animation: fadeUp 0.4s ease both; }
.welcome-title, .welcome-sub { animation: fadeUp 0.7s ease both; }

/* ---- front (home) page ---- */
.hero { position: relative; text-align: center; padding: 1.2rem 0 1.2rem; overflow: hidden; }
/* the 3D orb: three glowing rings turning around a pulsing core */
.orb-scene { width: 150px; height: 150px; margin: 0 auto 0.6rem; perspective: 700px; }
.orb { position: relative; width: 100%; height: 100%; transform-style: preserve-3d; animation: spin3d 12s linear infinite; }
.ring { position: absolute; inset: 0; border-radius: 50%; border: 2px solid; }
.ring.r1 { border-color: #6EB1FF; box-shadow: 0 0 14px #6EB1FF, inset 0 0 14px rgba(110,177,255,0.6); transform: rotateX(72deg); }
.ring.r2 { border-color: #4FE3B2; box-shadow: 0 0 14px #4FE3B2, inset 0 0 14px rgba(79,227,178,0.6); transform: rotateY(72deg); }
.ring.r3 { border-color: #FFFFFF; box-shadow: 0 0 10px #FFFFFF; transform: rotateZ(0deg) scale(0.78); }
.core {
    position: absolute; inset: 36%; border-radius: 50%;
    background: radial-gradient(circle at 32% 30%, #FFFFFF, #6EB1FF 55%, #4FE3B2);
    box-shadow: 0 0 34px #6EB1FF, 0 0 60px rgba(79,227,178,0.5); animation: pulse 2.6s ease-in-out infinite;
}
/* little lights floating up behind the title */
.dot { position: absolute; bottom: 0; width: 6px; height: 6px; border-radius: 50%; background: #6EB1FF; box-shadow: 0 0 10px #6EB1FF; opacity: 0; animation: rise linear infinite; }
.dot.g { background: #4FE3B2; box-shadow: 0 0 10px #4FE3B2; }
/* title: a light sweep runs across the letters */
.hero-title {
    font-size: 3.4rem; font-weight: 700; letter-spacing: 0.02em; display: inline-block;
    background: linear-gradient(90deg, #FFFFFF 0%, #6EB1FF 25%, #4FE3B2 50%, #6EB1FF 75%, #FFFFFF 100%);
    background-size: 200% auto; -webkit-background-clip: text; background-clip: text; color: transparent;
    -webkit-text-fill-color: transparent; animation: shine 6s linear infinite, fadeUp 0.9s ease both;
    filter: drop-shadow(2px 3px 4px var(--dark));
}
.hero-tag { font-size: 1.15rem; color: #C9D1DE; margin-top: 0.3rem; animation: fadeUp 0.9s ease 0.25s both; }
.hero-bn { font-size: 1.05rem; color: var(--accent); margin-top: 0.4rem; animation: fadeUp 0.9s ease 0.45s both; }
.land-section {
    margin: 1.8rem 0 1.4rem; padding: 1.1rem 1.4rem; border-radius: 20px; background: var(--bg);
    box-shadow: var(--inset); line-height: 1.7; color: #D5DBE6; text-align: center;
    animation: fadeUp 0.9s ease 0.6s both;
}
/* cards tilt toward the mouse a little, like a 3D plate */
.land-card {
    padding: 1.1rem 1.3rem 0.6rem; border-radius: 20px; background: var(--bg); box-shadow: var(--raised);
    min-height: 13.5rem; animation: fadeUp 0.9s ease 0.8s both; transition: transform 0.3s ease, box-shadow 0.3s ease;
}
.land-card:hover { transform: perspective(700px) rotateX(5deg) rotateY(-6deg) translateY(-8px); box-shadow: 12px 14px 26px var(--dark), -6px -6px 16px var(--light); }
.land-green { animation-delay: 1s; }
.land-green:hover { transform: perspective(700px) rotateX(5deg) rotateY(6deg) translateY(-8px); }
.land-blue { border-top: 4px solid #6EB1FF; }
.land-green { border-top: 4px solid #4FE3B2; }
.land-card-title { font-size: 1.25rem; font-weight: 600; margin-bottom: 0.4rem; }
.land-blue .land-card-title { color: #6EB1FF; }
.land-green .land-card-title { color: #4FE3B2; }
.land-card ul { padding-left: 1.1rem; line-height: 1.8; color: #D5DBE6; }
.land-heading { font-size: 1.3rem; font-weight: 600; text-align: center; margin: 2.2rem 0 0.9rem; }
.land-step {
    padding: 1rem 1.1rem; border-radius: 18px; background: var(--bg); box-shadow: var(--raised-sm);
    line-height: 1.6; color: #D5DBE6; min-height: 8.2rem; animation: pop 0.7s ease 1.1s both;
    transition: transform 0.25s ease;
}
.land-step:hover { transform: translateY(-6px) scale(1.03); }
.land-chips { text-align: center; }
.land-chips span {
    display: inline-block; margin: 0.25rem; padding: 0.4rem 0.9rem; border-radius: 14px;
    background: var(--bg); box-shadow: var(--inset); font-size: 0.9rem; color: var(--accent);
}
.land-note { text-align: center; color: #9AA0AB; font-size: 0.85rem; margin: 1rem 0 1.8rem; }
/* the big "Start chat" button */
[data-testid="stMain"] button[data-testid="stBaseButton-primary"],
[data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: #FFFFFF !important; color: #1B5FC4 !important; font-weight: 600; min-height: 3.4rem !important;
    border-radius: 18px; animation: glow 2.4s ease-in-out infinite;
}
[data-testid="stMain"] button[data-testid="stBaseButton-primary"] p { font-size: 1.15rem; }

/* ---- sign-in / create-account forms: pressed-in text boxes ---- */
[data-testid="stForm"] { background: transparent; border: none; padding: 0.4rem 0 0; }
[data-baseweb="input"] > div, [data-baseweb="base-input"] { background: var(--bg) !important; border: none !important; border-radius: 14px; }
[data-baseweb="input"] > div { box-shadow: var(--inset); }

/* ---- welcome screen ---- */
.welcome-title {
    text-align: center; font-size: 2.1rem; font-weight: 600; margin: 12vh 0 0.3rem;
    text-shadow: 2px 2px 4px var(--dark), -1px -1px 3px var(--light);
}
.welcome-sub { text-align: center; color: #9AA0AB; margin-bottom: 2rem; }
[data-testid="stMain"] .stButton button { min-height: 4.4rem; border-radius: 18px; box-shadow: var(--raised); }
[data-testid="stMain"] .stButton button:hover { transform: translateY(-3px); }
[data-testid="stMain"] .stButton button p { white-space: normal; overflow: visible; text-overflow: clip; }
</style>
"""


# Each mode gets its own color world, so the two screens feel clearly different.
MODE_THEMES = {
    # Documents (RAG): deep blue with a bright sky-blue accent
    "rag": {"bg": "#263250", "dark": "#172037", "light": "#354570", "side": "#1F2A45", "accent": "#6EB1FF"},
    # Standard chat: deep green with a mint accent
    "chat": {"bg": "#24403A", "dark": "#15282A", "light": "#33584F", "side": "#1D342F", "accent": "#4FE3B2"},
}


REDUCED_MOTION = """
<style>
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
"""


def apply_style() -> None:
    """Inject the base CSS into the page (call once near the top of app.py)."""
    st.markdown(CSS + REDUCED_MOTION, unsafe_allow_html=True)


def apply_mode_theme(mode: str) -> None:
    """Override the colors for the current mode (injected after the base CSS, so it wins)."""
    t = MODE_THEMES.get(mode, MODE_THEMES["rag"])
    st.markdown(
        f"""<style>
        :root {{ --bg: {t['bg']}; --dark: {t['dark']}; --light: {t['light']}; --accent: {t['accent']}; --side: {t['side']}; }}
        </style>""",
        unsafe_allow_html=True,
    )
