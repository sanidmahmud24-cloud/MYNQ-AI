"""RAG prompt and helpers (used by the terminal test now, and by the graph in Phase 6)."""

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from src import config

NOT_FOUND_TEXT = "I couldn't find this in the documents."

RAG_SYSTEM_PROMPT = f"""You are MyNQ AI, an assistant that answers questions using ONLY the context below.

Rules:
- Use only the information in the context. Do not use outside knowledge.
- If the context does not contain the answer, reply exactly: "{NOT_FOUND_TEXT}"
- Keep the answer short and clear. Answer in the same language as the question.

Context:
{{context}}"""


def format_context(docs) -> str:
    """Join retrieved chunks into one text block, labelled with their source."""
    parts = []
    for i, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        label = f"{source}, page {page}" if page else source
        parts.append(f"[{i}] ({label})\n{doc.page_content}")
    return "\n\n".join(parts)


def build_rag_messages(question: str, docs, history: list[BaseMessage] | None = None):
    """Build the message list sent to the LLM: system prompt + recent history + question."""
    system = RAG_SYSTEM_PROMPT.format(context=format_context(docs))
    recent = (history or [])[-config.HISTORY_MESSAGES:]
    return [SystemMessage(content=system), *recent, HumanMessage(content=question)]
