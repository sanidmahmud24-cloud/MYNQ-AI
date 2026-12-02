"""Phase 2: check that the Groq key and the Astra DB connection both work.

Run:  python check_connection.py
It never prints your keys, only success / error messages.
"""

import warnings

warnings.filterwarnings("ignore")  # hide harmless library warnings

from src import config


def check_env() -> bool:
    """Step 0: make sure .env has all the values."""
    missing = config.missing_secrets()
    if missing:
        print("[FAIL] .env is missing: " + ", ".join(missing))
        return False
    print("[ OK ] .env has all required values")
    return True


def check_groq() -> bool:
    """Step 1: ask Groq a very short question."""
    try:
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model=config.DEFAULT_MODEL,
            api_key=config.GROQ_API_KEY,
            max_tokens=200,
        )
        reply = llm.invoke("Reply with just the word: pong")
        print(f"[ OK ] Groq works (model: {config.DEFAULT_MODEL}) -> {reply.content.strip()[:40]!r}")
        return True
    except Exception as err:  # show a short, key-free message
        print(f"[FAIL] Groq error: {type(err).__name__}: {str(err)[:200]}")
        print("       Check GROQ_API_KEY in .env, and that the model name is still available.")
        return False


def check_astra() -> bool:
    """Step 2: connect to Astra DB and list its collections."""
    try:
        from astrapy import DataAPIClient

        client = DataAPIClient()
        db = client.get_database_by_api_endpoint(
            config.ASTRA_DB_API_ENDPOINT,
            token=config.ASTRA_DB_APPLICATION_TOKEN,
        )
        names = db.list_collection_names()
        print(f"[ OK ] Astra DB works. Collections now: {names or 'none yet'}")
        return True
    except Exception as err:
        print(f"[FAIL] Astra DB error: {type(err).__name__}: {str(err)[:200]}")
        print("       Check ASTRA_DB_API_ENDPOINT and ASTRA_DB_APPLICATION_TOKEN in .env,")
        print("       and that the database status is Active.")
        return False


if __name__ == "__main__":
    print("MyNQ AI - connection check\n")
    if not check_env():
        raise SystemExit(1)
    results = [check_groq(), check_astra()]
    print()
    print("All checks passed!" if all(results) else "Some checks failed - see messages above.")
    raise SystemExit(0 if all(results) else 1)
