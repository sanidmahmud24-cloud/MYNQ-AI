# MyNQ AI

**MyNQ = "My Query".** A chatbot web app where you ask questions about **your own documents** (PDF/TXT).

It has two modes, switchable from the sidebar:

- **RAG mode:** your question is converted to a vector, the most relevant chunks are fetched from Astra DB, and a Groq-hosted LLM answers **using only that context**. If the answer is not in your documents, it says *"I couldn't find this in the documents."* instead of guessing.
- **Standard chat mode:** a normal conversation with the LLM, no retrieval.

The flow between the modes is orchestrated with **LangGraph**.

## Live demo

**Ask about Sanid** — a public assistant that answers questions about the author (education, projects, skills), in Bangla or English, by typing or voice:

**https://ask-sanid.streamlit.app**

It answers only from the author's profile (`profile/`), says *"I don't have that information about Sanid."* when something is not in it, and limits each visit to 20 questions. The full app (Documents and Chat workspaces, accounts) runs locally with `streamlit run app.py`; see the setup steps below.

> Screenshots: _(add a screenshot of the app here)_

## Features

- Chat UI with conversation history (Streamlit)
- Model selector (Groq models), RAG / Standard chat toggle
- Answers stream word by word, like ChatGPT
- Works in **Bangla and English** (a Bangla question can be answered from an English document)
- New chat, clear chat, delete a chat, list of previous conversations — **saved to a local file**, so they survive a refresh/restart
- Welcome screen with clickable example questions
- **Accounts (optional):** sign in with a username and password; every person gets their own chats and their own documents. Switch on with `ENABLE_LOGIN=true` in `.env` (and `SIGNUP_CODE=...` so only invited people can create an account). Google sign-in is also possible — see `GOOGLE_LOGIN_SETUP.md`
- A **home page** that explains the project, with a **Start chat** button, a rotating 3D orb and other CSS animations (switched off automatically if your system asks for reduced motion)
- **Voice input** with a microphone button inside the message box (Bangla, English or auto-detect, via Groq Whisper) — needs microphone permission in the browser
- A sidebar you can close (**«**) for a full-width chat and re-open (**»**), like Claude
- **Suggested follow-up questions** under every answer
- An interactive **3D particle background** on the home page that follows the mouse
- **Web search** in the Chat workspace (DuckDuckGo, free, no key; switch off with the sidebar toggle) — answers come with web sources
- Two workspaces with separate chat histories and their own look: **📚 Documents (RAG)** and **💬 Chat**
- Soft 3D (neumorphism) dark design: raised buttons and bubbles, pressed-in input and active items; chat list in the sidebar, Documents / Chat switch at the top of the sidebar, model picker on top
- Sources shown under each RAG answer (expandable)
- Upload PDF/TXT from the sidebar — usable immediately in RAG mode
- Friendly error messages (missing keys, rate limits, network, empty knowledge base)

## Tech stack

| Purpose | Tool |
|---|---|
| Language | Python 3.12 |
| UI | Streamlit |
| LLM framework / orchestration | LangChain + LangGraph |
| LLM | Groq (`langchain-groq`) |
| Embeddings | Hugging Face `intfloat/multilingual-e5-small` (384 dims, multilingual, runs locally, ~470 MB first download) |
| Vector database | DataStax Astra DB (`langchain-astradb`) |
| Documents | `pypdf` (PDF) + plain text |
| Web search (Chat) | `ddgs` (DuckDuckGo, no API key) |
| Secrets | `python-dotenv` |

## How it works

```
Ingest (once):   PDF/TXT -> chunks -> embeddings -> Astra DB

Ask (RAG mode):  question -> embedding -> top-4 similar chunks -> Groq LLM
                 ("answer only from this context") -> answer + sources

LangGraph:       START -> route --(rag)--> retrieve -> generate_rag -> END
                                \--(chat)-> generate_chat -> END
```

## Setup (Windows PowerShell)

1. **Get free accounts and keys**
   - Groq API key: https://console.groq.com
   - Astra DB: https://astra.datastax.com — create a **Serverless (Vector)** database, then copy its **API Endpoint** and generate an **Application Token** (role: Database Administrator).

2. **Create the virtual environment and install packages**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   If PowerShell says *"running scripts is disabled"*:
   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
   ```

3. **Add your secrets**
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` and fill in the values (no quotes, no spaces around `=`). **Never commit `.env`.**

4. **Check the connections**
   ```powershell
   python check_connection.py
   ```

5. **Add documents** — put PDF/TXT files in `data/` and run:
   ```powershell
   python ingest.py            # safe to run twice (no duplicates)
   python ingest.py --clear    # empty the collection first
   ```
   (Or skip this and upload files from the app sidebar.)

6. **Run the app**
   ```powershell
   streamlit run app.py
   ```
   The first question after start takes ~30 s while the embedding model loads.

## "Ask about me" page (for recruiters and clients)

A second, public, read-only page: visitors ask about **you** and get answers only from your own files, with sources.

1. Put your CV / project notes in `profile/` (PDF or TXT). **Only information you are happy for everybody to read** — no phone number, home address, ID numbers or passwords.
2. Load them (use `--clear` to start fresh):
   ```powershell
   python ingest_profile.py --clear
   ```
3. Run it (the main app uses port 8501, so use another port):
   ```powershell
   streamlit run ask_me.py --server.port 8502
   ```
4. Change the owner name, model and visit limits in `src/config.py` (`PROFILE_*`).

It never makes things up (it says "I don't have that information…"), refuses questions that are not about you, and limits each visit to 20 questions. **Publishing it online is a separate step** (hosting, secrets, a spending/usage check on your Groq key); do not share a public link before you have thought about that.

## Moving the project to another computer

1. Copy the project folder **without** `venv\` and `__pycache__\` (zip it, or use GitHub — but never commit `.env` or `.streamlit\secrets.toml`).
2. Install **Python 3.12** (the versions in `requirements.txt` were tested on 3.12.10).
3. In the project folder:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Bring your secrets over by a safe way (USB stick, password manager) — **not** by email or chat:
   `.env` and, if you use Google sign-in, `.streamlit\secrets.toml`. Or create new ones from `.env.example` / `.streamlit\secrets.toml.example`.
5. `streamlit run app.py`. The first question downloads the embedding model again (~470 MB).

What comes along: your documents (they live in Astra DB in the cloud) and your keys. What does not: the chat history (`chat_history\`, copy that folder if you want it) and the downloaded model (it downloads again).

## Project structure

```
app.py               Streamlit UI (entry point)
ingest.py            Load docs from data/ -> chunk -> embed -> store in Astra DB
ask_me.py            The public "Ask about me" page
ingest_profile.py    Load profile/ into the "Ask about me" collection
check_connection.py  Test Groq + Astra DB connection
chat_cli.py          Terminal test: standard chat
rag_cli.py           Terminal test: RAG
graph_cli.py         Terminal test: both modes through LangGraph
src/
  config.py          Env vars and constants (models, chunk size, top_k)
  llm.py             Groq LLM factory
  embeddings.py      Hugging Face embedding model
  vectorstore.py     Astra DB vector store
  loaders.py         PDF/TXT loading and text splitting
  ingestion.py       Shared "save chunks" logic
  prompts.py         RAG prompt and helpers
  graph.py           LangGraph state, nodes, routing
  errors.py          Friendly error messages
  websearch.py       DuckDuckGo web search for the Chat workspace
  landing.py         The home (front) page
  background3d.py    Interactive 3D particle background of the home page
  followups.py       Suggested follow-up questions
  voice.py           Voice input (speech to text with Groq Whisper)
  chat_store.py      Save/load conversations (chat_history/conversations.json)
  style.py           Custom CSS for the soft 3D look
.streamlit/config.toml  Theme colors and upload size limit
data/                Your source documents (main app)
profile/             Your public profile files (Ask about me page)
```

## Notes and limits

- Free tiers have limits (Groq requests per minute/day, Astra storage). Check their pricing pages.
- The embedding model is multilingual (Bangla + English), but retrieval quality can still vary by language and document. Vectors from different embedding models are not compatible: if you change `EMBEDDING_MODEL` in `src/config.py`, use a new `ASTRA_DB_COLLECTION` (or run `python ingest.py --clear`) and re-add your documents.
- With Voice input, your recording is sent to Groq to be turned into text.
- With Web search on, the text of your question is sent to DuckDuckGo. Turn the toggle off for private questions. The free search can occasionally return nothing; the chat then answers without it.
- You can change your password in the sidebar (🔑 Change password). Accounts have no e-mail check and no "forgot password"; a page refresh signs you out (your chats are kept). Without `ENABLE_LOGIN=true` there is no login: anyone who can open the app uses **your** keys and sees the **same** documents. Do not expose it publicly with private data.
- Conversations are saved in `chat_history/conversations.json` (git-ignored) on the machine running the app. It is meant for a single local user; do not rely on it for a shared deployment.
- Scanned (image-only) PDFs have no text and are skipped.

## Documentation

- [PRD.md](PRD.md) — product requirements
- [SRS.md](SRS.md) — software requirements specification
