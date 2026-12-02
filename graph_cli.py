"""Phase 6: test both modes through the LangGraph graph (terminal, no UI).

Run:  python graph_cli.py
Commands:  /rag   switch to RAG mode      /chat   switch to standard chat
           exit   quit
"""

import warnings

warnings.filterwarnings("ignore")

from src import config
from src.embeddings import get_embeddings
from src.graph import build_graph
from src.vectorstore import get_vectorstore


def main() -> None:
    print("Loading embedding model and connecting to Astra DB ...")
    app = build_graph(get_vectorstore(get_embeddings()))

    mode = "rag"
    messages = []  # chat history, carried from turn to turn
    print(f"\nMyNQ AI - graph test. Mode: {mode.upper()}  (type /rag, /chat or exit)\n")

    while True:
        try:
            text = input(f"[{mode}] You: ").strip()
        except EOFError:
            break
        if text.lower() in {"exit", "quit"}:
            break
        if text in {"/rag", "/chat"}:
            mode = text[1:]
            print(f"-> switched to {mode.upper()} mode\n")
            continue
        if not text:
            continue

        try:
            result = app.invoke(
                {
                    "messages": messages,
                    "question": text,
                    "mode": mode,
                    "model_name": config.DEFAULT_MODEL,
                }
            )
        except Exception as err:
            print(f"[error] {type(err).__name__}: {str(err)[:200]}\n")
            continue

        messages = result["messages"]  # keep the updated history
        print(f"\nBot: {result['answer']}")
        sources = {
            f"{d.metadata.get('source')}" + (f" p.{d.metadata['page']}" if d.metadata.get("page") else "")
            for d in result.get("context", [])
        }
        if sources:
            print("Sources: " + ", ".join(sorted(sources)))
        print()


if __name__ == "__main__":
    main()
