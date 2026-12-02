"""Groq LLM factory.

One small function that builds a chat model for a given Groq model name.
The rest of the app (graph, UI) will call get_llm(model_name).
"""

from langchain_groq import ChatGroq

from src import config


def get_llm(model_name: str | None = None) -> ChatGroq:
    """Return a Groq chat model.

    model_name: one of config.GROQ_MODELS (defaults to config.DEFAULT_MODEL).
    """
    if not config.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Add it to your .env file.")

    return ChatGroq(
        model=model_name or config.DEFAULT_MODEL,
        api_key=config.GROQ_API_KEY,
        temperature=0.3,   # low = more focused, less random answers
        max_tokens=2048,   # upper limit for the reply length
    )
