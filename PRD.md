# Product Requirements Document (PRD)
## MyNQ AI — RAG Chatbot with LangGraph (Document Q&A Bot)

| | |
|---|---|
| Product name | **MyNQ AI** (MyNQ = "My Query": ask your own documents) |
| Version | 2.1 (Draft) |
| Date | 2026-11-30 |
| Owner | Developer (Brain Station 23 intern) |
| Status | Phases 1–9 implemented (README written); git commit pending owner approval |

---

## 1. Overview

A Streamlit web app that lets a user chat with an LLM in two modes:

- **RAG Mode** — answers questions using only the user's own documents (PDF/TXT), retrieved from a vector database.
- **Standard Chat Mode** — a normal conversation with the LLM, no retrieval.

Mode routing is orchestrated with LangGraph.

## 2. Problem Statement

LLMs do not know the contents of a user's private documents and tend to invent answers when asked about them. Users need a simple way to ask questions about their own files and get grounded answers, with an honest "not found" when the documents do not contain the answer.

## 3. Goals

1. Answer questions grounded in uploaded/ingested documents, with visible sources.
2. Refuse to hallucinate: say "I couldn't find this in the documents" when context is missing.
3. Offer a general chat mode in the same app.
4. Serve as a hands-on learning project for RAG, LangChain, and LangGraph.

### Non-Goals (v1)
- Multi-user accounts, authentication, or permissions.
- E-mail verification, password reset, roles, admin screens or billing. (Multiple users are supported through username + password accounts; see §6.3.)
- Support for file types other than PDF and TXT.
- Production deployment, scaling, or monitoring.
- Fine-tuning or training models.

## 4. Target User

A single developer/student (the owner) who wants to query personal documents (notes, papers, manuals). Beginner in AI; values readable, well-commented code and learning over speed.

## 5. User Stories

| ID | As a user, I want to… | So that… |
|---|---|---|
| US-1 | ask questions about my documents | I get answers without reading everything |
| US-2 | see which chunks were used | I can verify the answer |
| US-3 | get an honest "not found" reply | I'm not misled by made-up answers |
| US-4 | switch between RAG and Standard Chat | I can use the bot for general questions too |
| US-5 | choose the Groq model | I can trade off speed vs quality |
| US-6 | start a new chat and switch between previous chats | I can keep topics separate |
| US-7 | clear the current chat | I can start over cleanly |
| US-8 | upload PDF/TXT from the UI | new documents are usable immediately |

## 6. Features & Scope

### 6.1 Core (MVP)
- Streamlit chat UI (`st.chat_message`, `st.chat_input`) with conversation history.
- Sidebar: model selector, mode toggle, New Chat, conversation list, Clear Chat.
- RAG pipeline: query embedding → top-k similarity search in Astra DB → grounded generation.
- Standard chat via Groq LLM.
- LangGraph graph with conditional routing (`route → retrieve → generate_rag` / `generate_chat`).
- Offline ingestion script (`ingest.py`) for files in `data/`, with option to clear the collection to avoid duplicates.
- Expandable "Sources" section in RAG mode.

### 6.3 Improvements added after the 9 phases (v1.2)
- **Streaming answers:** the reply appears word by word, like ChatGPT.
- **Bangla support:** multilingual embeddings; a Bangla question can be answered from English documents and vice versa. Vectors from different embedding models are incompatible, so the new model uses its own collection (`documents_multi`); the old `documents` collection is left untouched.
- **Saved conversations:** chats are written to `chat_history/conversations.json` (git-ignored) so they survive page refresh/restart; individual conversations can be deleted.
- **UI polish:** welcome message with clickable example questions, helper captions, upload limit label (10 MB), and Sources are hidden when the answer is "not found".
- **Soft 3D design (v1.4, chosen by the owner from several options):** neumorphism — every surface shares one base color and depth comes only from two shadows: *raised* (cards, buttons, user bubble) and *inset* (message box, model picker, assistant reply panel, the open chat, the active mode). Buttons lift on hover and press in on click. Built on top of the v1.3 chat layout: narrow centered column, hidden Streamlit toolbar/footer.
- **Two separate workspaces (v1.5):** a switch at the top of the sidebar flips between **📚 Documents (RAG)** and **💬 Chat**. Each has its own chat history (like separate sections in Claude), its own color world (Documents = deep blue with a sky-blue accent; Chat = deep green with a mint accent), its own welcome text, example questions and input placeholder. The Knowledge base (upload) panel only appears in Documents. The last-open chat of each workspace is remembered.
- **Web search in Chat (v1.5):** the Chat workspace can look the question up on the web (DuckDuckGo via `ddgs`, free, no key) and answer with sources; a sidebar toggle switches it off. Reason: small models invent facts about less-known companies (e.g. Brain Station 23). Trade-off: the question text is sent to DuckDuckGo, and the free service can occasionally fail (the chat then answers without it and says so).
- **Home (front) page (v1.6):** the first page shows what MyNQ AI is — title, tagline (English + Bangla), a short description, cards for the two workspaces, "How it works" in 3 steps, short notes (languages, streaming, saved chats, privacy of web search) — and a big **Start chat →** button (top and bottom) that opens the chat. A **🏠 Home page** button in the sidebar returns to it. The home page has no sidebar and uses the colors of the last-used workspace.
- **Animated look (v1.7):** pure CSS, no extra libraries or internet needed. A slowly drifting blue and green glow behind every page; on the home page a rotating 3D orb (three glowing rings around a pulsing core), little lights floating up, a light sweeping across the "MyNQ AI" title, sections that fade in one after another, workspace cards that tilt like 3D plates on hover, steps that lift on hover, and a softly pulsing **Start chat** button. In the chat, messages fade in. Animations switch off automatically for users who set "reduce motion" in their system.
- **Client-demo features (v1.8):** (1) **Bangla voice input** — a microphone button inside the message box, next to Send (like ChatGPT); the recording is turned into text by Groq's Whisper model (language set in the sidebar: Bangla, English, auto) and sent like a typed question. (2) **Suggested follow-up questions** — after each answer (not after "not found") three clickable questions generated by the AI in the language of the answer. (3) **Interactive 3D home-page background** — a turning cloud of glowing points joined by lines, drawn on a canvas with real 3D rotation and perspective; it turns toward the mouse, needs no library or internet, and removes itself when the chat opens.
- **Closable sidebar (v1.8):** the sidebar can be closed with a **«** button for a full-width chat and re-opened with a **»** button at the top-left, like Claude.
- **"Ask about me" bot (v1.9) — `ask_me.py`:** a second, public, read-only page for recruiters and clients: a visitor asks about the owner (skills, projects, education) in Bangla or English, by typing or voice, and gets short answers with the source pieces and clickable follow-up questions. It answers **only** from the files in `profile/` (stored in its own Astra DB collection `ask_me_profile`, separate from the private documents), speaks about the owner in the third person, says "I don't have that information" instead of inventing (e.g. a phone number that is not in the files), politely refuses anything not about the owner (coding help, jokes, "ignore your rules"), and has no upload, delete, sidebar, web search or saved history. Each visit is limited to 20 questions of at most 300 characters so strangers cannot use up the free quota. It uses the bigger model (`gpt-oss-120b`) because wrong facts about a real person matter. Run with `streamlit run ask_me.py --server.port 8502`; to publish it online see README (hosting is a separate step).
- **Accounts and separate data (v2.1):** the owner chose **username + password accounts** instead of Google. With `ENABLE_LOGIN=true` in `.env` the home page shows **Sign in** and **Create account** tabs (name, username, password twice, and an invitation code if `SIGNUP_CODE` is set). Every person gets their **own chats** (one file per user) and their **own documents** (each chunk carries an owner tag and every search is filtered to the owner plus "shared" documents); the sidebar shows the name and a **Log out** button. Passwords are stored only as salted scrypt hashes, five wrong passwords lock an account for 10 minutes, and the app never says whether a username exists. Without `ENABLE_LOGIN` the app works exactly as before (local mode, one user). A signed-in person can **change their password** from the sidebar (🔑). **Honest limits:** there is no e-mail check and no "forgot password" (use `SIGNUP_CODE` to keep strangers out); a page refresh signs the person out (they sign in again; their chats are kept); all users share the owner's Groq key and Astra DB (free limits) and the owner can see everything in the Astra website. *Optional extra:* Google sign-in still exists in the code and switches on if `.streamlit/secrets.toml` has an `[auth]` section (`GOOGLE_LOGIN_SETUP.md`); it is not used. The public "Ask about me" page never uses login.
- **Chat layout (v1.3):** Sidebar = New chat + chat list + collapsible Knowledge base; the model picker and the **RAG (my documents) / Standard chat** switch moved to a top bar. The look is done with CSS (`src/style.py`) and a theme (`.streamlit/config.toml`); Streamlit cannot reach pixel-perfect ChatGPT parity — that would need a custom web frontend (e.g. Next.js).

### 6.2 Later Phase
- Sidebar PDF/TXT uploader that ingests into Astra DB.
- Error handling, spinners, README, git commit (push only with explicit permission).

## 7. Tech Stack

Python 3.12, Streamlit, LangChain, LangGraph, Groq (`langchain-groq`), Hugging Face `intfloat/multilingual-e5-small` embeddings (384-dim, local, Bangla + English; replaced `all-MiniLM-L6-v2`), DataStax Astra DB (`langchain-astradb`), `langchain-text-splitters`, `pypdf`, `python-dotenv`. (`langchain-community` is intentionally **not** used: it is being sunset; standalone packages are used instead.)

## 8. Default RAG Parameters

| Parameter | Value |
|---|---|
| Chunk size / overlap | 1000 / 200 chars (`RecursiveCharacterTextSplitter`) |
| Embedding dimension | 384 |
| Retrieval | Similarity search, top_k = 4 |
| History sent to LLM | Last ~6 messages |

## 9. Delivery Plan (Phases)

| Phase | Deliverable |
|---|---|
| 1 | Project setup, venv, requirements, structure |
| 2 | Connection check (Groq + Astra DB) |
| 3 | Standard chat in terminal |
| 4 | Ingestion pipeline |
| 5 | RAG in terminal |
| 6 | LangGraph orchestration |
| 7 | Streamlit UI |
| 8 | UI document upload |
| 9 | Polish, README, git commit |

Each phase is built, demonstrated, and explained (in Bangla) before the next begins.

## 10. Success Metrics / Definition of Done

- `streamlit run app.py` launches the app.
- User can pick a model, switch modes, create/switch chats, and see history.
- RAG answers to in-document questions are correct and show sources.
- Out-of-document questions return an honest "not found" reply.
- No secrets in the repository; README explains setup and running.

## 11. Risks & Assumptions

| Risk / Assumption | Mitigation |
|---|---|
| Library APIs change frequently | Check installed versions before coding; avoid deprecated imports |
| Groq model names/availability change | Fetch/verify current model list; keep list in `config.py` |
| Free-tier rate limits (Groq, Astra) | Trim history; handle API errors gracefully |
| Duplicate chunks on repeated ingestion | Option to clear collection before ingest |
| First-run embedding model download is slow | Cache with `st.cache_resource`; document in README |
| Secret leakage | `.env` in `.gitignore`; provide `.env.example` only |

Assumes: Windows + PowerShell + VS Code, Python 3.12.10, valid Groq and Astra DB accounts.
