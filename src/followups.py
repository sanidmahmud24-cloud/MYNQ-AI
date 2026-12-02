"""Suggest three short follow-up questions after an answer (like the suggestion chips in ChatGPT)."""

import re

from langchain_groq import ChatGroq

from src import config

PROMPT = (
    "Below is a question and the answer that was given. Write exactly 3 short follow-up questions "
    "the user might ask next. Rules: same language as the answer; each under 12 words; "
    "one per line; no numbering, no bullets, no quotes, nothing else.\n\n"
    "Question: {question}\n\nAnswer: {answer}"
)


def suggest_followups(question: str, answer: str, model_name: str | None = None) -> list[str]:
    """Return up to 3 follow-up questions, or [] if anything goes wrong (it is only a nice extra)."""
    if not config.GROQ_API_KEY or not answer.strip():
        return []
    try:
        llm = ChatGroq(
            model=model_name or config.DEFAULT_MODEL,
            api_key=config.GROQ_API_KEY,
            temperature=0.5,
            max_tokens=400,
            reasoning_effort="low" if "gpt-oss" in (model_name or config.DEFAULT_MODEL) else None,
        )
        reply = llm.invoke(PROMPT.format(question=question[:400], answer=answer[:1200]))
        lines = [re.sub(r"^[\s\-\*\d\.\)\"']+|[\"']+$", "", ln).strip() for ln in reply.content.splitlines()]
        return [ln for ln in lines if 4 <= len(ln) <= 120][:3]
    except Exception:
        return []
