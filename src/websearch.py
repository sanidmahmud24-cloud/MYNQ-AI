"""Web search for Standard chat, using DuckDuckGo (free, no API key).

NOTE: the text of the user's question is sent to DuckDuckGo. The UI tells the user this
and lets them switch web search off.
"""

MAX_RESULTS = 4
MIN_WORDS = 3  # very short messages ("hi", "thanks") are not worth a search
BACKENDS = ("auto", "duckduckgo", "bing")  # tried in this order until one returns results


def should_search(question: str) -> bool:
    """Skip tiny messages like greetings."""
    return len(question.split()) >= MIN_WORDS


def web_search(question: str, max_results: int = MAX_RESULTS) -> tuple[list[dict], str]:
    """Search the web. Returns (results, error_message).

    Each result is {"title", "url", "snippet"}. On any failure we return ([], reason)
    so the chat can still answer without the web.
    """
    try:
        from ddgs import DDGS  # imported here so the app still starts if the package is missing
    except ImportError:
        return [], "ddgs package is not installed"

    # The free search service is sometimes flaky ("No results" for a query that worked a second ago),
    # so try a few times, with different search engines behind it.
    last_error = ""
    for backend in BACKENDS:
        try:
            raw = DDGS().text(question, max_results=max_results, backend=backend)
            results = [
                {"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
                for r in raw
                if r.get("href")
            ]
            if results:
                return results, ""
            last_error = "NoResults"
        except Exception as err:  # rate limit, no internet, blocked by a firewall, ...
            last_error = type(err).__name__
    return [], last_error


def format_results(results: list[dict]) -> str:
    """Turn results into a numbered text block for the prompt."""
    return "\n\n".join(
        f"[{i}] {r['title']} ({r['url']})\n{r['snippet']}" for i, r in enumerate(results, start=1)
    )
