"""Phase 5: RAG Mode in the terminal (no UI yet).

Run:  python rag_cli.py
Ask a question about your documents. Type 'exit' to quit.
Shows the answer AND the chunks that were used.
"""

import warnings

warnings.filterwarnings("ignore")

from src import config
from src.embeddings import get_embeddings
from src.llm import get_llm
from src.prompts import build_rag_messages
from src.vectorstore import get_vectorstore


def main() -> None:
    print("Loading embedding model and connecting to Astra DB ...")
    store = get_vectorstore(get_embeddings())
    llm = get_llm()

    print(f"\nMyNQ AI - RAG mode (model: {config.DEFAULT_MODEL}, top_k: {config.TOP_K})")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            question = input("You: ").strip()
        except EOFError:
            break
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue

        try:
            # 1) Retrieve: find the chunks closest in meaning to the question.
            results = store.similarity_search_with_score(question, k=config.TOP_K)
            docs = [doc for doc, _score in results]

            # 2) Generate: LLM answers using only those chunks.
            reply = llm.invoke(build_rag_messages(question, docs))
        except Exception as err:
            print(f"[error] {type(err).__name__}: {str(err)[:200]}\n")
            continue

        print(f"\nBot: {reply.content.strip()}\n")
        print("Sources used:")
        if not results:
            print("  (no chunks found - is the database empty? run ingest.py)")
        for i, (doc, score) in enumerate(results, start=1):
            source = doc.metadata.get("source", "unknown")
            page = doc.metadata.get("page")
            where = f"{source}, page {page}" if page else source
            preview = doc.page_content[:90].replace("\n", " ")
            print(f"  [{i}] {where}  (similarity {score:.2f})  \"{preview}...\"")
        print()


if __name__ == "__main__":
    main()
