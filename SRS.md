# Software Requirements Specification (SRS)
## MyNQ AI — RAG Chatbot with LangGraph (Document Q&A Bot)

| | |
|---|---|
| Product name | **MyNQ AI** |
| Version | 2.1 (Draft) |
| Date | 2026-11-30 |
| Related | PRD.md, PROJECT_PLAN.md |

---

## 1. Introduction

### 1.1 Purpose
Defines the functional and non-functional requirements of the RAG Chatbot, to guide phased implementation and testing.

### 1.2 Scope
A single-user Streamlit application offering RAG-based document Q&A and standard LLM chat, orchestrated by LangGraph, using Groq (LLM), local Hugging Face embeddings, and Astra DB (vector store).

### 1.3 Definitions
- **RAG** — Retrieval-Augmented Generation.
- **Chunk** — a fragment of a document stored as one vector.
- **top_k** — number of chunks retrieved per query.
- **Collection** — Astra DB container for vectors.

## 2. Overall Description

### 2.1 System Context
```
User ── Streamlit UI (app.py) ── LangGraph (graph.py)
                                   ├─ retrieve ── Astra DB  (embeddings: HF multilingual-e5-small, local)
                                   └─ generate_* ── Groq API
ingest.py / UI uploader ── loaders → split → embed → Astra DB
```

### 2.2 User Class
Single local user; no authentication.

### 2.3 Operating Environment
Windows 11, PowerShell, Python 3.12, internet access (Groq, Astra DB, first-time model download).

### 2.4 Constraints
- Secrets only in `.env`; never logged or committed.
- Embedding dimension fixed at 384 (matches Astra collection).
- Use currently supported (non-deprecated) library APIs. `langchain-community` is not used (sunset); use `langchain-text-splitters`, `pypdf`, and the standalone integration packages. Dependency versions are pinned in `requirements.txt`.
- Code must be simple, small-file, well-commented.

### 2.5 Assumptions
Valid Groq API key and Astra DB endpoint/token exist; documents are PDF or UTF-8 TXT.

## 3. Functional Requirements

### 3.1 Configuration
| ID | Requirement |
|---|---|
| FR-1 | The system shall load `GROQ_API_KEY`, `ASTRA_DB_API_ENDPOINT`, `ASTRA_DB_APPLICATION_TOKEN`, `ASTRA_DB_COLLECTION` (default `documents_multi`) from `.env`. |
| FR-2 | `config.py` shall hold constants: chunk size 1000, overlap 200, top_k 4, history window 6, embedding model name, model list. |
| FR-3 | The system shall report a clear message if a required variable is missing. |

### 3.2 Connection Check
| ID | Requirement |
|---|---|
| FR-4 | A test script (`check_connection.py`) shall make one short Groq call and print success/failure. *(Implemented in Phase 2; passed.)* |
| FR-5 | The script shall verify Astra DB connectivity and print success/failure with an actionable error. |

### 3.3 Ingestion
| ID | Requirement |
|---|---|
| FR-6 | The system shall load all `.pdf` (via `pypdf`) and `.txt` files from `data/`. |
| FR-7 | The system shall split text with `RecursiveCharacterTextSplitter` (1000/200). |
| FR-8 | The system shall embed chunks with `intfloat/multilingual-e5-small` (Bangla + English; uses the `passage: ` / `query: ` prefixes; replaced `all-MiniLM-L6-v2` in v1.2) and store them in Astra DB with source metadata (filename, page where available). |
| FR-9 | `ingest.py` shall print the number of chunks stored. |
| FR-10 | `ingest.py` shall provide an option (`--clear`) to clear the collection first. Additionally, each chunk gets a stable id (SHA-1 of source + page + text), so re-running ingest on the same files overwrites instead of duplicating. *(Phase 4: implemented; verified — 2 runs, 2 chunks in DB.)* |
| FR-11 | Unsupported or unreadable files shall be skipped with a warning, not crash the run. |

### 3.4 LangGraph Workflow
| ID | Requirement |
|---|---|
| FR-12 | State (TypedDict) shall contain: `messages`, `question`, `mode` (`rag`/`chat`), `model_name`, `context`, `answer`. |
| FR-13 | Node `route` shall conditionally direct to `retrieve` (rag) or `generate_chat` (chat). |
| FR-14 | Node `retrieve` shall fetch top_k similar chunks and place them in `context`. |
| FR-15 | Node `generate_rag` shall prompt the LLM with the question, retrieved context, and recent history, instructing it to answer only from context. |
| FR-16 | If the context lacks the answer, the reply shall be "I couldn't find this in the documents." *(Phase 5: terminal prototype `rag_cli.py` + `src/prompts.py` done; verified with in-document question → correct answer with sources, and 2 out-of-document questions → "not found". Retrieval/generation will be wrapped as graph nodes in Phase 6.)* |
| FR-17 | Node `generate_chat` shall answer using chat history only, with no retrieval. *(Phase 3: terminal prototype `chat_cli.py` + `src/llm.py` `get_llm()` done; chat memory verified. Will be wrapped into the graph in Phase 6.)* |
| FR-18 | Only the last ~6 messages shall be sent to the LLM. |
| FR-19 | Graph shall be: `START → route → (rag) retrieve → generate_rag → END` / `(chat) generate_chat → END`. *(Phase 6: implemented in `src/graph.py` as `build_graph(store)`; tested via `graph_cli.py` — RAG answer with sources, "not found" reply, chat with memory, and mode switching all verified. `route` falls back to chat for unknown modes. History is carried by the caller via `state["messages"]`.)* |

### 3.5 User Interface
| ID | Requirement |
|---|---|
| FR-20 | The app shall start with `streamlit run app.py`. |
| FR-21 | Main area shall render the conversation with `st.chat_message` and accept input via `st.chat_input`. |
| FR-22 | Sidebar shall include a model selector populated from currently available Groq models. Verified list (2026-11-30, in `config.py`): `openai/gpt-oss-20b` (default), `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`. |
| FR-23 | Sidebar shall include a RAG / Standard Chat mode toggle. |
| FR-24 | Sidebar shall include a New Chat button that creates a new conversation. |
| FR-25 | Sidebar shall list previous conversations; clicking one switches to it; each can be deleted (🗑). Conversations are persisted to `chat_history/conversations.json` and restored after a refresh/restart (FR-36). |
| FR-26 | Sidebar shall include a Clear Chat button for the active conversation. |
| FR-27 | In RAG mode, an expandable section shall show the source chunks (and filename) used for each answer. Sources shall be hidden when the answer is the "not found" reply (v1.2). |
| FR-28 | Embedding model and vector store shall be cached with `st.cache_resource`. |
| FR-29 | A spinner shall be shown while generating a response. *(Phase 7: FR-20–29 implemented in `app.py`; verified with a headless UI test and in a real browser — model select, mode toggle, New Chat, conversation list, Clear chat, sources expander. Note: the first question after start takes ~30 s while the embedding model loads; later ones are fast.)* |

### 3.6 Document Upload (later phase)
| ID | Requirement |
|---|---|
| FR-30 | Sidebar shall provide a PDF/TXT uploader. |
| FR-31 | Uploaded files shall be chunked, embedded, and stored in Astra DB, and be retrievable in RAG mode without restarting the app. |
| FR-32 | The UI shall show how many chunks were added or an error message. *(Phase 8: FR-30–32 implemented in `app.py`; shared logic in `src/ingestion.py`, `load_upload()` in `src/loaders.py`. Verified: an uploaded text became answerable immediately in RAG mode (before: "not found", after: correct answer) and was cleaned up afterwards. Limits: PDF/TXT only, max 10 MB per file, scanned (image-only) PDFs are skipped with a warning. The browser file-picker click itself was not tested by hand.)* |

### 3.6b Improvements (v1.2)
| ID | Requirement |
|---|---|
| FR-35 | Answers shall be streamed token by token (`graph.stream` with `stream_mode=["messages","values"]`, only `AIMessageChunk`s from `generate_rag` / `generate_chat` are shown). *(Verified: streamed text equals the final answer; first words in ~0.5–3 s.)* |
| FR-36 | Conversations (title + displayed messages + sources) shall be saved to `chat_history/conversations.json` after every change, written atomically; a missing or corrupt file shall start an empty history. The folder is git-ignored. LLM history is rebuilt from the saved messages. *(Verified: round-trip, corrupt file, restore after browser reload.)* |
| FR-37 | Retrieval shall work for Bangla and English: a Bangla question can be answered from an English document. *(Verified with 5 Bangla/English questions, incl. a correct "not found".)* Each embedding model shall use its own Astra DB collection. |
| FR-38 | An empty chat shall show a welcome box with clickable example questions (RAG and chat sets); the box disappears once a question is sent. Upload limit shown in the uploader is 10 MB (`.streamlit/config.toml`). |

| FR-41 | (v1.5) The app shall offer two workspaces, **Documents (RAG)** and **Chat**, chosen with a switch at the top of the sidebar (replaces the top-bar switch of FR-23/FR-39). Every conversation stores its `mode`; each workspace lists only its own chats and keeps its own open chat (`active = {"rag": id, "chat": id}` plus the last used mode in `conversations.json`; older files without a mode are treated as RAG). Each workspace has its own color theme (`MODE_THEMES` in `src/style.py`: Documents = deep blue `#263250` / accent `#6EB1FF`, Chat = deep green `#24403A` / accent `#4FE3B2`; `apply_mode_theme()` must be called in the main area *after* `apply_style()`, because the sidebar comes earlier in the page and its CSS would lose), welcome title/sub-title, examples and input placeholder; the Knowledge base upload panel is shown only in Documents. The two switch boxes always keep their own color — **Documents = blue, Chat = green** (colored label and ring; the clicked/open one turns white with a darker shade of its color for the label and a soft glow) — whichever workspace is open. A tab holding state from an older version is detected and rebuilt from the file. *(Verified headless and in a real browser: separate histories, saved per mode, switch back restores each history.)* |
| FR-42 | (v1.5) The embedding model / vector store shall load lazily: Standard chat must not wait for it (first reply ~3 s); in Documents it is loaded in the main thread before streaming starts (first RAG question after a restart still takes ~25–40 s). |
| FR-43 | (v1.5) In Chat workspace the system prompt shall tell the model it has no internet access and must say so plainly when unsure about a specific company/person/event, instead of inventing details, and point the user to the Documents workspace. *(Reason: `gpt-oss-20b` answered "What is Brain Station 23?" with invented facts — a video-game location, a film studio. After the prompt change it says it is not familiar; `gpt-oss-120b` knows the basics. Model knowledge, not a bug in the app.)* |
| FR-44 | (v1.5) Web search in the Chat workspace (replaces the "no internet" limitation of FR-43 when switched on). Graph: `route → (chat) web_search → generate_chat`. `web_search` (src/websearch.py, package `ddgs`, free, no key) searches DuckDuckGo for the question (top 4: title, URL, snippet), skipping messages shorter than 3 words and when the sidebar toggle **🌐 Web search** is off (default on). It tries the backends `auto`, `duckduckgo`, `bing` in turn because the free service is sometimes flaky. The results are given to the LLM as untrusted text (instructions inside them must be ignored) and the answer lists them under **Sources** (title, URL, snippet). If the search fails the chat still answers from the model's own knowledge and shows a small notice. **Privacy:** the question text is sent to DuckDuckGo; the toggle's caption says so. *(Verified: "What is Brain Station 23?" — before: invented facts; with web: correct company description with 4 sources; web OFF: no sources; greeting: no search; simulated search failure: still answered.)* |
| FR-45 | (v1.6) A home page (`src/landing.py`) shall be the first page on every page load: title "MyNQ AI", tagline (English + Bangla), a short description, two workspace cards, "How it works" (Add / Ask / Answer), "Good to know" chips and the DuckDuckGo privacy note, and a **Start chat →** button (shown at the top and at the bottom). The sidebar is hidden on this page. Clicking the button sets `session_state.started = True` and opens the chat; the sidebar button **🏠 Home page** sets it back to False. The `.env` check runs before the home page. *(Verified headless — landing → chat → home → chat → a RAG answer — and in a real browser: layout and the Start chat click.)* |
| FR-46 | (v1.7) The UI shall be animated using CSS only (no extra package, works offline), all in `src/style.py` and the hero markup in `src/landing.py`: drifting glow behind the page (`stApp::before`), a 3D orb (`.orb` with rings and core), floating dots, a light sweep on the home title, staggered fade-in of home sections, 3D tilt on workspace cards, hover lift on steps, a pulsing Start chat button, fade-in of chat messages and of the welcome text. `prefers-reduced-motion` shall disable all animations and transitions. *(Verified in a real browser: orb, title sweep, drifting glow and fully visible sections; headless flow test still passes. Motion itself can only be judged by watching the page.)* |
| FR-47 | (v1.8) Follow-up suggestions (`src/followups.py`): after an answer that is not the "not found" reply, the app asks the model (low reasoning effort, ≤400 tokens) for exactly 3 short questions in the answer's language, stores them in the conversation (`followups`, saved with the chat), and shows them as clickable buttons under the last answer ("✨ Ask next"); clicking one sends it as a question; they are cleared when a new question is asked; any failure just means no suggestions. *(Verified: English and Bangla suggestions in ~1 s; clicking one gave a correct answer and new suggestions; none after "not found". Note: in Documents mode a suggestion may ask for something the documents do not contain — the bot then answers "not found".)* |
| FR-48 | (v1.8) Voice input (`src/voice.py`): a **microphone button inside the message box**, next to Send, like ChatGPT (`st.chat_input(accept_audio=True, audio_sample_rate=16000)`). A typed message arrives as text; a recording arrives as a WAV file, which is sent to Groq `whisper-large-v3` and the text is used as the question (typed text, if any, goes first). The language it listens for (Bangla `bn`, English `en`, auto) is chosen with the sidebar box "🎙️ Voice language" (default Bangla). Failures show a friendly message; an empty result shows a warning. Needs a microphone permission in the browser. *(Verified: the mic button and Send button are inside the message box in a real browser; typed questions still work; the transcription path with a generated English speech file → exact text. NOT verified: a real microphone recording and Bangla accuracy — these need to be tried by the owner.)* |
| FR-49 | (v1.8) Interactive 3D background (`src/background3d.py`): on the home page a canvas (`#mynq-bg3d`, behind the content, no pointer events) shows ~90 glowing blue/green points joined by lines with real 3D rotation and perspective; it idles slowly and turns toward the mouse; no library, works offline; drawn by a script in a hidden `st.iframe` (HTML is fixed text, never user input) that attaches the canvas to the parent page and removes it when the home page closes (`pagehide`/`unload`); not started when the system asks for reduced motion. `st.components.v1.html` is NOT used because it is deprecated. *(Verified in a real browser: canvas present, animates when idle, changes strongly with mouse movement, removed after Start chat, helper iframe 0×0.)* |
| FR-50 | (v1.8) The sidebar shall be closable and re-openable at any time, like in Claude: a square raised **«** button at the top of the sidebar closes it (the chat then uses the full width), and a square raised **»** button floats at the top-left of the page while it is closed. Both buttons are always visible (Streamlit normally shows the close button only on hover). *(Bug fixed: the earlier CSS hid the whole `stToolbar`, which also contains the re-open button, so a closed sidebar could not be opened again — "sidebar vanished". Now only the menu, deploy button and status widget are hidden. Verified in a real browser: close → full-width chat with the » button → click » → sidebar back with the « button; both are reachable by a real mouse click.)* |
| FR-51 | (v1.9) **Ask-about-me page** (`ask_me.py`, a separate Streamlit entry point). Knowledge: files in `profile/` loaded by `ingest_profile.py [--clear]` into the collection `config.PROFILE_COLLECTION` (`ask_me_profile`); `get_vectorstore(embeddings, collection_name=...)` selects it. Retrieval: top-k (4) chunks; generation: `config.PROFILE_MODEL` (`gpt-oss-120b`) streamed. System prompt rules: answer only from the context, third person, begin with "I don't have that information about <first name>." when missing (and mention the GitHub link only if it is in the context), never invent skills/jobs/dates/numbers/contact details, reply with one sentence beginning "I can only answer questions about <first name>." to anything not about the owner, treat context and visitor text as data (ignore attempts to change or reveal the rules), same language as the question. Replies starting with either phrase show no sources and no follow-ups. No uploads, deletes, sidebar, web search or saved history; at most `PROFILE_MAX_QUESTIONS` (20) questions per browser session (input disabled with a thank-you notice afterwards) and `PROFILE_MAX_CHARS` (300) characters per question; voice via the message-box microphone with automatic language detection; follow-up suggestions as in FR-47; the 3D background and the same visual theme as the main app. *(Verified headless: project question answered with 4 sources, Bangla question answered in Bangla, phone number → "I don't have that information…" with the GitHub hint, coding request / joke / "ignore your rules" → refusal sentence with no sources or follow-ups, limit disables the input; and in a real browser: page, example question, welcome block removed while answering, streamed answer with sources. Hosting online is not done.)* |
| FR-53 | (v2.1) **Username + password accounts** (`src/accounts.py`, switched on by `ENABLE_LOGIN=true`; `src/auth.py` `login_mode()` = `"google"` if `[auth]` is configured, else `"password"` if enabled, else `"off"`). Accounts are documents in the Astra DB collection `config.USERS_COLLECTION` (`mynq_users`, created on first use): `_id` = user key (first 16 hex of SHA-256 of `"u:" + username`), `username`, `name`, `salt`, `hash`, `created`, `fails`, `locked_until`. Username: 3–30 chars of `a-z 0-9 . _ -` (case-insensitive, unique); password ≥ 8 characters and not equal to the username; if `SIGNUP_CODE` is set the code must match (constant-time compare). The password is never stored: only a salted **scrypt** hash (n=2^14, r=8, p=1) compared in constant time. After `MAX_FAILED_LOGINS` (5) wrong passwords the account is locked for `LOCK_MINUTES` (10); "no such user" and "wrong password" give the same message and take similar time. The home page shows **Sign in** / **Create account** tabs (`st.form`, Enter submits); a signed-in person is kept in `session_state.account` (so a page refresh signs them out; chats are saved per user, so nothing is lost); `sign_out()` clears it and returns to the home page. Everything else (per-user chat files, owner-tagged documents and owner-filtered search) is as in FR-52, with the key from the username. No e-mail check and no password reset. *Hardening after a real first-use error:* the first account created on a brand-new `mynq_users` collection once failed with `DataAPIResponseException` (the collection was not ready for a moment), although the account was in fact saved; every collection call is now retried up to 4 times, a "collection already exists" race is ignored, and Astra errors now show the friendly "Astra DB problem" message. Chunk ids stay unchanged for documents without an owner (the id only includes the owner when there is one), because the earlier id change had created duplicate chunks of one file; those 4 identical duplicates were removed. `migrate_legacy.py --user NAME` gives old, owner-less documents to an account. *(Verified through the real forms: tabs shown when signed out and no chat box; account created; wrong password refused and stays signed out; Alice's private document answered for Alice ("BLUEFOX-77") and "not found" for Bob; per-user chat files without usernames in the names; Log out returns to the sign-in page; and by direct tests: duplicate name, short password, bad name, password = name, no plain password in the stored document, lock after 5 wrong passwords, signup-code enforcement. The test collection was dropped afterwards.)* |
| FR-54 | (v2.1) **Change password**: in the sidebar of a signed-in password account, an expander "🔑 Change password" with a form (current password, new password, repeat). `accounts.change_password(username, old, new)` first checks the current password through `login()` (so wrong guesses count toward the 5-try lock, and a locked account cannot be used to guess), then requires ≥ 8 characters, different from the username and from the current password, stores a new salted scrypt hash and resets the failure counter. Not shown for Google or local mode. *(Verified with a throw-away test account: wrong current password, too short, same as current, correct change — old password stops working, new one works — and through the real form: mismatch message, wrong-current message, success message; the test collection was dropped and only the test user's chat file removed.)* |
| FR-52 | (v2.0, optional — not used by the owner) **Google sign-in and per-user data** (`src/auth.py`). Login is on only when `st.secrets["auth"]` contains `client_id`, `client_secret`, `redirect_uri`, `cookie_secret`, `server_metadata_url` (Streamlit built-in OIDC, package Authlib); otherwise *local mode* (`current_user()` returns a local user, nothing filtered, original chat file). Login on: nobody passes the `.env` check without a signed-in user with a verified email; the home page shows **Sign in with Google** (`st.login()`), or a "no access" notice when `ALLOWED_EMAILS` is set and the email is not in it, with Log out. The **user key** = first 16 hex characters of SHA-256 of the lower-cased email; the email itself is never stored with data or used in file names. **Chats:** `chat_history/u_<key>.json` per user (`chat_store.load/save(user_key)`), reloaded when another user signs in on the same tab. **Documents:** `store_documents(..., owner)` adds `metadata.owner` and includes it in the chunk id; the graph passes `owner` and `retrieve` searches with the Astra filter `{"owner": {"$in": [owner, "shared"]}}` (`owner_filter`); the empty-knowledge-base probe uses the same filter; the uploader shows "Your documents are private to your account". `ingest.py --owner shared` publishes documents to all users; `migrate_legacy.py --owner EMAIL [--shared FILE...]` gives old, owner-less chunks an owner. The sidebar shows the user's name and a Log out button. Setup guide: `GOOGLE_LOGIN_SETUP.md`; template `.streamlit/secrets.toml.example` (the real file is git-ignored). *(Verified with simulated users — a real Google sign-in has NOT been tested because it needs the owner's Google OAuth client: signed-out → only the Sign-in button; not on allow-list → notice and no Start button; Alice's private document answered for Alice ("BLUEFOX-77") and "not found" for Bob; separate chat files without the email in the name; Alice's chat restored on return; Astra filter isolation checked directly; local mode regression passes.)* |
| FR-40 | (v1.4) The visual style shall be "soft 3D" (neumorphism): one base color (`#2B2F36`), raised surfaces (buttons, cards, user bubble, expanders) and inset surfaces (input box, model picker, assistant reply panel, open chat, active mode, upload dropzone) built from a dark and a light shadow; buttons lift on hover and press in on click. All of it lives in `src/style.py` and `.streamlit/config.toml`. *(Verified in a real browser: sidebar, top bar, welcome cards, chat bubbles, streamed answer.)* |
| FR-39 | (v1.3) The UI shall use a ChatGPT-style layout: dark theme (`.streamlit/config.toml`), custom CSS (`src/style.py`) with a centered ≤780 px column, right-aligned user bubbles, rounded input, hidden Streamlit toolbar/footer. Sidebar: **New chat**, chat list (active chat highlighted, 🗑 delete), collapsible **Knowledge base** (upload), **Clear this chat**. Top bar: model selector (FR-22) and a mode switch labelled **RAG (my documents) / Standard chat** (FR-23) with a caption explaining the active mode. *(Verified in a real browser and with the headless UI test; the user bubble is flush right.)* |

### 3.7 Error Handling
| ID | Requirement |
|---|---|
| FR-33 | Missing keys, empty vector DB, network/API/rate-limit errors shall display a friendly message instead of a stack trace. |
| FR-34 | If RAG mode is used with an empty collection, the user shall be told to ingest documents. *(Phase 9: FR-33/34 implemented via `src/errors.py` + `app.py`; verified: missing key → "Missing in .env: GROQ_API_KEY", bad model → friendly message, empty collection → "The knowledge base is empty…", rate-limit/auth/network messages unit-tested.)* |

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Security | API keys only in `.env`; `.env` in `.gitignore`; keys never printed or logged. `.env.example` has empty values. |
| NFR-2 | Performance | Embedding model loads once per session; typical response begins within a few seconds of retrieval on a normal connection. |
| NFR-3 | Reliability | External API failures shall not crash the app. |
| NFR-4 | Usability | UI is self-explanatory; chat-style interaction. |
| NFR-5 | Maintainability | Small modules per `src/` structure; clear names; comments; no deprecated imports; pinned dependencies in `requirements.txt`. |
| NFR-6 | Portability | Runs on Windows with Python 3.12 inside a `venv`. |
| NFR-7 | Cost | Uses free-tier friendly services; history trimmed to limit tokens. |
| NFR-8 | Documentation | README covers setup, `.env` configuration, ingestion, running, and a screenshots placeholder. |

## 5. External Interfaces

| Interface | Detail |
|---|---|
| Groq API | Via `langchain-groq`; auth with `GROQ_API_KEY`. |
| Astra DB | Via `langchain-astradb`; endpoint + token; vector collection dim 384, similarity metric cosine. |
| Hugging Face | `intfloat/multilingual-e5-small` (~470 MB) downloaded once and run locally. |
| File system | `data/` for source documents; `.env` for secrets. |

## 6. Data Requirements

**Stored chunk (Astra DB):** `content` (text), `vector` (384 floats), `metadata` {`source` filename, `page` (PDF only)}.

**Saved chats (`chat_history/conversations.json`):** `{"conversations": {id: {"title", "display": [{"role","content","sources"?}]}}, "active": id}`. **Session data (in memory):** the loaded conversations, active conversation id, selected model and mode.

## 7. Project Structure

```
app.py · ingest.py · check_connection.py · chat_cli.py · rag_cli.py · graph_cli.py · requirements.txt · .env · .env.example · .gitignore · README.md
src/{__init__, config, llm, embeddings, vectorstore, loaders, ingestion, prompts, errors, chat_store, style, websearch, landing, followups, voice, background3d, graph}.py; ask_me.py; ingest_profile.py; profile/; migrate_legacy.py; src/auth.py; src/accounts.py; GOOGLE_LOGIN_SETUP.md; .streamlit/secrets.toml.example; .streamlit/config.toml; chat_history/ (git-ignored)
data/   (contains sample_company_policy.txt, a test document)
```

## 8. Acceptance Criteria & Traceability

| Phase | Verifies | Acceptance test |
|---|---|---|
| 2 | FR-1–5 | Test script prints success for Groq and Astra DB |
| 3 | FR-17 | Terminal question returns Groq answer |
| 4 | FR-6–11 | Running `ingest.py` prints chunk count; second run without clear option offers/clears, no duplicates |
| 5 | FR-14–16 | In-document question answered with chunks listed; out-of-document question gives "not found" |
| 6 | FR-12–19 | Both modes work through the compiled graph |
| 7 | FR-20–29 | UI behaves per sidebar/chat requirements |
| 8 | FR-30–32 | Uploaded file answerable in RAG mode immediately |
| 9 | FR-33–34, NFR-1,8 | Errors handled gracefully; README present; no secrets in repo |

## 9. Open Items
- ~~Project name~~ — decided: **MyNQ AI** (project folder: `C:\MyNQ AI`). Before market launch: check Google/GitHub/domain/trademark for name conflicts.
- Final Groq model list (verify current availability at implementation time).
