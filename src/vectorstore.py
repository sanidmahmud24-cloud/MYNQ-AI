"""Astra DB vector store (where the chunks and their vectors are saved)."""

from langchain_astradb import AstraDBVectorStore

from src import config


def get_vectorstore(embeddings, collection_name: str | None = None) -> AstraDBVectorStore:
    """Connect to an Astra DB collection (created automatically if missing).

    collection_name: defaults to the main collection from .env; the "Ask about me" bot passes its own.
    """
    missing = config.missing_secrets()
    if missing:
        raise ValueError("Missing in .env: " + ", ".join(missing))

    return AstraDBVectorStore(
        collection_name=collection_name or config.ASTRA_DB_COLLECTION,
        embedding=embeddings,
        api_endpoint=config.ASTRA_DB_API_ENDPOINT,
        token=config.ASTRA_DB_APPLICATION_TOKEN,
        metric="cosine",  # how "closeness" between vectors is measured
    )
