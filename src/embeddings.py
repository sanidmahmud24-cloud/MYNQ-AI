"""Embedding model: turns text into a list of 384 numbers (a "vector").

We use a multilingual model (supports Bangla and English, and can match a Bangla
question to an English document). It runs on your own computer (free).
The first run downloads it (~470 MB).
"""

from langchain_huggingface import HuggingFaceEmbeddings

from src import config


class E5Embeddings(HuggingFaceEmbeddings):
    """multilingual-e5 models expect a short prefix: "passage: " for documents, "query: " for questions."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return super().embed_documents([config.EMBEDDING_DOC_PREFIX + t for t in texts])

    def embed_query(self, text: str) -> list[float]:
        return super().embed_query(config.EMBEDDING_QUERY_PREFIX + text)


def get_embeddings() -> E5Embeddings:
    """Return the embedding model."""
    return E5Embeddings(
        model_name=config.EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},  # unit-length vectors work best with cosine
    )
