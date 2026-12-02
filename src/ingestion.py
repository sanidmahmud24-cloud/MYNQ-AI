"""Shared "save chunks to Astra DB" logic, used by ingest.py and by the UI uploader."""

import hashlib

from src.loaders import split_documents


def make_id(chunk) -> str:
    """Stable id from the chunk's owner + source + page + text.

    Same chunk -> same id, so ingesting the same file twice overwrites instead of duplicating.
    The owner is part of the id, so two people uploading the same file never overwrite each other.
    """
    key = f"{chunk.metadata.get('source')}|{chunk.metadata.get('page')}|{chunk.page_content}"
    owner = chunk.metadata.get("owner")
    if owner:  # without an owner the id stays exactly what it was before sign-in existed
        key = f"{owner}|{key}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()


def store_documents(store, docs, owner: str | None = None) -> int:
    """Split documents into chunks, embed them and save them. Returns the chunk count.

    owner: the user key that may read these chunks ("shared" = everybody).
           None = no tag (local mode, one user).
    """
    chunks = split_documents(docs)
    if not chunks:
        return 0
    if owner:
        for c in chunks:
            c.metadata["owner"] = owner
    store.add_documents(chunks, ids=[make_id(c) for c in chunks])
    return len(chunks)


def owner_filter(owner: str | None) -> dict | None:
    """The Astra DB filter that limits a search to what this user may read.

    A signed-in user reads their own chunks plus the "shared" ones. None = no filter (local mode).
    """
    if not owner:
        return None
    return {"owner": {"$in": [owner, "shared"]}}
