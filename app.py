"""MyNQ AI - Streamlit chat UI.

Two workspaces, each with its own look and its own chat history:
  - Documents (RAG): answers come only from your uploaded files, with sources.
  - Chat: a normal AI chat, no documents.

Run:  streamlit run app.py
"""

import warnings

warnings.filterwarnings("ignore")

from itertools import chain
from uuid import uuid4

import streamlit as st
from langchain_core.messages import AIMessageChunk

from src import chat_store, config
from src.accounts import change_password
from src.auth import LOCAL_KEY, current_user, is_allowed, login_mode, owner_of, sign_out
from src.embeddings import get_embeddings
from src.errors import friendly_error
from src.followups import suggest_followups
from src.graph import build_graph
from src.ingestion import owner_filter, store_documents
from src.landing import show_landing
from src.loaders import load_upload
from src.prompts import NOT_FOUND_TEXT
from src.style import apply_mode_theme, apply_style
from src.vectorstore import get_vectorstore
from src.voice import LANGUAGES, transcribe

st.set_page_config(page_title="MyNQ AI", page_icon="💬", initial_sidebar_state="expanded")
apply_style()

MAX_UPLOAD_MB = 10  # keep uploads small on the free tier

MODE_LABELS = {"rag": "📚 Documents", "chat": "💬 Chat"}
LABEL_TO_MODE = {label: mode for mode, label in MODE_LABELS.items()}

# Everything that differs between the two workspaces lives here.
WORKSPACE = {
    "rag": {
        "badge": "📚 Documents · answers only from your files",
        "title": "Ask your documents",
        "sub": "Upload PDF or TXT files in the sidebar, then ask anything about them",
        "placeholder": "Ask about your documents ...",
        "examples": [
            "How many days of annual leave do employees get?",
            "অসুস্থতার ছুটি কত দিন?",
            "When are business travel expenses reimbursed?",
        ],
    },
    "chat": {
        "badge": "💬 Chat · the AI's own knowledge",
        "title": "How can I help today?",
        "sub": "A normal AI chat. Your documents are not used here",
        "placeholder": "Message MyNQ AI ...",
        "examples": [
            "Explain RAG in simple words",
            "Write a short Python function that reverses a string",
            "বাংলায় একটা ছোট কবিতা লেখো",
        ],
    },
}


# ---------- Cached resources (loaded once, reused on every rerun) ----------

@st.cache_resource(show_spinner="Loading embedding model and connecting to Astra DB (first time only) ...")
def load_store():
    """Build the embedding model and the Astra DB vector store once."""
    return get_vectorstore(get_embeddings())


@st.cache_resource(show_spinner=False)
def load_graph():
    """Compile the LangGraph once. load_store is passed as a function, so the embedding
    model loads on the first RAG question - Standard chat does not wait for it."""
    return build_graph(load_store)


def ingest_uploads(files, owner: str | None = None) -> tuple[int, list[str]]:
    """Save uploaded PDF/TXT files to Astra DB, tagged with the owner. Returns (chunks added, warnings)."""
    total, warnings_list = 0, []
    store = load_store()
    for f in files:
        if f.size > MAX_UPLOAD_MB * 1024 * 1024:
            warnings_list.append(f"{f.name}: larger than {MAX_UPLOAD_MB} MB, skipped")
            continue
        try:
            docs = load_upload(f.name, f.getvalue())
            if not docs:
                warnings_list.append(f"{f.name}: no readable text (scanned PDF?), skipped")
                continue
            total += store_documents(store, docs, owner)
        except Exception as err:
            warnings_list.append(f"{f.name}: {friendly_error(err)}")
    return total, warnings_list


# ---------- Conversations (saved to chat_history/conversations.json) ----------
# conversation = {"mode": "rag"|"chat", "title": str, "display": [{"role", "content", "sources"?}, ...]}
# session_state.active = {"rag": id or None, "chat": id or None}  (the open chat of each workspace)

USER_KEY = LOCAL_KEY   # replaced below once we know who is signed in
OWNER = None


def persist() -> None:
    chat_store.save(st.session_state.conversations, st.session_state.active, st.session_state.mode, USER_KEY)


def conversations_of(mode: str) -> list[tuple[str, dict]]:
    """The saved chats that belong to one workspace, oldest first."""
    return [(cid, c) for cid, c in st.session_state.conversations.items() if c["mode"] == mode]


def new_conversation(mode: str) -> None:
    cid = uuid4().hex[:8]
    st.session_state.conversations[cid] = {"mode": mode, "title": "New chat", "display": []}
    st.session_state.active[mode] = cid
    persist()


def ensure_active(mode: str) -> None:
    """Make sure this workspace has an open chat (reopen the latest, or start a new one)."""
    if st.session_state.active.get(mode) not in st.session_state.conversations:
        mine = conversations_of(mode)
        if mine:
            st.session_state.active[mode] = mine[-1][0]
        else:
            new_conversation(mode)


def session_state_is_valid() -> bool:
    """False when the browser tab still holds state from an older version of the app
    (for example after the code changed while the page was open)."""
    s = st.session_state
    return (
        isinstance(s.get("conversations"), dict)
        and isinstance(s.get("active"), dict)
        and s.get("mode") in MODE_LABELS
        and all(isinstance(c, dict) and "mode" in c for c in s.conversations.values())
    )


# Stop early with a clear message if .env is incomplete.
missing = config.missing_secrets()
if missing:
    st.error("Missing in .env: " + ", ".join(missing))
    st.stop()

# ---------- Who is using the app? ----------
# Login off (the default): one local user, as before.
# Login on (ENABLE_LOGIN=true, or Google configured): nobody gets past this point without signing in.
user = current_user()
allowed = user is not None and is_allowed(user)
if user is None or not allowed:
    apply_mode_theme(st.session_state.get("mode", "rag"))
    show_landing(user, allowed, login_mode())  # shows the sign-in form (or "no access") and nothing else
    st.stop()

USER_KEY = user["key"]    # names this user's chat file
OWNER = owner_of(user)    # tags this user's documents; None in local mode (no tagging, no filtering)

# Load this user's chats. Done again when a different person signs in on the same browser tab.
if not session_state_is_valid() or st.session_state.get("user_key") != USER_KEY:
    saved, active, last_mode = chat_store.load(USER_KEY)
    st.session_state.conversations = saved
    st.session_state.active = active
    st.session_state.mode = last_mode
    st.session_state.user_key = USER_KEY
    st.session_state.started = False

# The first page is the home page. "Start chat" opens the chat (the sidebar's Home button comes back here).
if not st.session_state.get("started", False):
    apply_mode_theme(st.session_state.mode)
    if show_landing(user, allowed, login_mode()):
        st.session_state.started = True
        st.rerun()
    st.stop()


# ---------- Sidebar ----------

with st.sidebar:
    st.markdown("### 💬 MyNQ AI")
    if not user["local"]:
        st.caption(f"👤 {user['name']}")

    # The workspace switch: it decides the look, the chat list and the tools shown below.
    picked = st.segmented_control(
        "Workspace", list(MODE_LABELS.values()), default=MODE_LABELS[st.session_state.mode],
        key="mode_label", label_visibility="collapsed", width="stretch",
    )
    if picked in LABEL_TO_MODE and LABEL_TO_MODE[picked] != st.session_state.mode:
        st.session_state.mode = LABEL_TO_MODE[picked]
        persist()
    mode = st.session_state.mode
    ensure_active(mode)
    ui = WORKSPACE[mode]

    if st.button("✏️  New chat", use_container_width=True):
        new_conversation(mode)

    st.caption("Document chats" if mode == "rag" else "Chats")
    for cid, c in reversed(conversations_of(mode)):
        is_active = cid == st.session_state.active[mode]
        left, right = st.columns([5, 1])
        if left.button(
            c["title"], key=f"conv_{cid}", use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state.active[mode] = cid
            persist()
            st.rerun()
        if right.button("🗑", key=f"del_{cid}", help="Delete this chat"):
            del st.session_state.conversations[cid]
            if st.session_state.active[mode] == cid:
                st.session_state.active[mode] = None
            ensure_active(mode)
            persist()
            st.rerun()

    # The microphone button sits inside the message box (like ChatGPT); this is the language it listens for.
    voice_lang = st.selectbox("🎙️ Voice language", list(LANGUAGES), key="voice_lang")

    st.divider()
    if mode == "rag":  # documents only matter in the Documents workspace
        with st.expander("📚 Knowledge base", expanded=True):
            if OWNER:
                st.caption("🔒 Your documents are private to your account.")
            # Changing the key resets the uploader after a successful upload.
            uploads = st.file_uploader(
                "Upload PDF or TXT",
                type=["pdf", "txt"],
                accept_multiple_files=True,
                key=f"uploader_{st.session_state.get('upload_round', 0)}",
            )
            if uploads and st.button("📥 Add to knowledge base", use_container_width=True):
                with st.spinner("Reading, embedding and saving ..."):
                    added, problems = ingest_uploads(uploads, OWNER)
                st.session_state.upload_note = (added, problems)
                st.session_state.upload_round = st.session_state.get("upload_round", 0) + 1
                st.rerun()

            note = st.session_state.get("upload_note")
            if note:
                added, problems = note
                if added:
                    st.success(f"Added {added} chunk(s). You can ask about them now.")
                for p in problems:
                    st.warning(p)

    if mode == "chat":  # the web only matters in the Chat workspace
        st.toggle(
            "🌐 Web search", value=True, key="web_on",
            help="When on, your question is searched on DuckDuckGo and the AI answers using the results (with sources).",
        )
        st.caption("When on, your question text is sent to DuckDuckGo.")

    if st.button("🏠 Home page", use_container_width=True):
        st.session_state.started = False
        st.rerun()

    if user["provider"] == "password":  # only our own accounts have a password to change
        with st.expander("🔑 Change password"):
            with st.form("change_password_form", clear_on_submit=True):
                old_pw = st.text_input("Current password", type="password", key="cp_old")
                new_pw = st.text_input("New password (8+ characters)", type="password", key="cp_new")
                new_pw2 = st.text_input("Repeat the new password", type="password", key="cp_new2")
                change = st.form_submit_button("Change password", use_container_width=True)
            if change:
                if new_pw != new_pw2:
                    st.error("The two new passwords are not the same.")
                else:
                    try:
                        changed, pw_message = change_password(user["username"], old_pw, new_pw)
                    except Exception as err:
                        changed, pw_message = False, friendly_error(err)
                    (st.success if changed else st.error)(pw_message)

    if not user["local"] and st.button("🚪 Log out", use_container_width=True):
        sign_out()

    if st.button("🧹 Clear this chat", use_container_width=True):
        _c = st.session_state.conversations[st.session_state.active[mode]]
        _c["display"], _c["title"] = [], "New chat"
        persist()
        st.rerun()


# ---------- Main chat area ----------

# Colors of the current workspace. This must come AFTER the base style in the page
# (the sidebar is earlier in the page than the main area, so calling it inside the sidebar loses).
apply_mode_theme(mode)

conv = st.session_state.conversations[st.session_state.active[mode]]

# Top bar: model picker on the left, a badge that says which workspace you are in.
top_left, top_right = st.columns([2, 3])
with top_left:
    model_name = st.selectbox("Model", config.GROQ_MODELS, label_visibility="collapsed")
with top_right:
    st.markdown(f'<div class="mode-badge">{ui["badge"]}</div>', unsafe_allow_html=True)


def show_sources(sources: list[dict]) -> None:
    """Expandable box listing the chunks used for an answer."""
    with st.expander(f"Sources ({len(sources)})"):
        for s in sources:
            st.markdown(f"**{s['label']}**")
            st.caption(s["text"])


def stream_answer(inputs: dict, holder: dict):
    """Run the graph and yield the answer text piece by piece (like ChatGPT typing).

    The final graph state (answer, context) is stored in `holder` when the stream ends.
    """
    for kind, data in load_graph().stream(inputs, stream_mode=["messages", "values"]):
        if kind == "messages":
            piece, meta = data
            # Only real token chunks (AIMessageChunk) - the finished messages that nodes
            # return are also streamed, and would repeat the text.
            if (
                isinstance(piece, AIMessageChunk)
                and meta.get("langgraph_node") in ("generate_rag", "generate_chat")
                and isinstance(piece.content, str)
                and piece.content
            ):
                yield piece.content
        else:
            holder["state"] = data


# Draw the saved messages of this conversation.
for msg in conv["display"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            show_sources(msg["sources"])

clicked = None  # set when the user clicks an example or a suggested follow-up question

# Suggested follow-up questions under the last answer.
if conv["display"] and conv["display"][-1]["role"] == "assistant" and conv.get("followups"):
    st.caption("✨ Ask next")
    for i, suggestion in enumerate(conv["followups"]):
        if st.button(suggestion, key=f"fu_{st.session_state.active[mode]}_{i}", use_container_width=True):
            clicked = suggestion

# Welcome screen with clickable example questions (only for an empty chat).
welcome = st.empty()  # a placeholder, so we can remove the welcome box as soon as a question is sent
if not conv["display"]:
    with welcome.container():
        st.markdown(f'<div class="welcome-title">{ui["title"]}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="welcome-sub">{ui["sub"]}</div>', unsafe_allow_html=True)
        for col, (i, example) in zip(st.columns(3), enumerate(ui["examples"])):
            if col.button(example, key=f"ex_{mode}_{i}", use_container_width=True):
                clicked = example

# The message box has a microphone button inside it. Typed text arrives as text; a recording arrives
# as audio, which Groq Whisper turns into text. Either way it becomes a normal question.
box = st.chat_input(ui["placeholder"], accept_audio=True, audio_sample_rate=16000)
typed, recording = (box, None) if isinstance(box, str) or box is None else (box.text, box.audio)

question = typed or None
if recording is not None:
    try:
        with st.spinner("🎙️ Listening ..."):
            heard = transcribe(recording.getvalue(), LANGUAGES[voice_lang])
        if heard:
            question = (typed + " " + heard).strip() if typed else heard
        else:
            st.warning("I could not hear any words. Try again, a little closer to the microphone.")
    except Exception as err:
        st.error(friendly_error(err))
question = question or clicked
if question:
    welcome.empty()
    conv["followups"] = []  # the old suggestions belong to the previous answer
    prior_history = chat_store.history_from_display(conv["display"])

    with st.chat_message("user"):
        st.markdown(question)
    conv["display"].append({"role": "user", "content": question})

    with st.chat_message("assistant"):
        holder: dict = {}
        try:
            if mode == "rag":
                load_store()  # load the embedding model here (main thread), not inside the graph's worker thread
            stream = stream_answer(
                {
                    "messages": prior_history, "question": question, "mode": mode, "model_name": model_name,
                    "owner": OWNER or "",
                    "web_enabled": mode == "chat" and st.session_state.get("web_on", True),
                },
                holder,
            )
            with st.spinner("Thinking ..."):
                first = next(stream, None)  # wait for the first words
            streamed = st.write_stream(chain([first] if first else [], stream))
        except Exception as err:
            st.error(friendly_error(err))
            conv["display"].pop()  # remove the question that failed
            persist()
            st.stop()

        state = holder.get("state", {})
        answer = streamed or state.get("answer", "")
        if not streamed and answer:
            st.markdown(answer)

        context = state.get("context", [])
        not_found = answer.strip().startswith(NOT_FOUND_TEXT.rstrip("."))
        # Show sources only when the answer really came from them.
        if mode == "rag":
            sources = [] if not_found else [
                {
                    "label": d.metadata.get("source", "unknown")
                    + (f", page {d.metadata['page']}" if d.metadata.get("page") else ""),
                    "text": d.page_content,
                }
                for d in context
            ]
        else:  # chat: the web pages the answer was based on
            sources = [
                {"label": "🌐 " + r["title"], "text": f"{r['url']}\n\n{r['snippet']}"}
                for r in state.get("web_results", [])
            ]
        if sources:
            show_sources(sources)
        if mode == "chat" and state.get("web_error"):
            st.caption("🌐 Web search was not available this time, so this answer uses only the AI's own knowledge.")

        # RAG found nothing: tell the user if that is because the knowledge base is empty.
        if mode == "rag" and not context:
            try:
                flt = owner_filter(OWNER)
                probe = load_store().similarity_search("document", k=1, **({"filter": flt} if flt else {}))
                if not probe:
                    st.info("The knowledge base is empty. Upload a PDF/TXT in the sidebar (or run ingest.py), then ask again.")
            except Exception:
                pass

    conv["display"].append({"role": "assistant", "content": answer, "sources": sources})
    first_turn = conv["title"] == "New chat"
    if first_turn:
        conv["title"] = question[:30] + ("..." if len(question) > 30 else "")
    # Three clickable follow-up questions (skipped when the answer was "not found").
    if answer and not not_found:
        with st.spinner("✨ Thinking of follow-up questions ..."):
            conv["followups"] = suggest_followups(question, answer, model_name)
    persist()
    st.rerun()  # redraw: shows the new title in the sidebar and the follow-up questions
