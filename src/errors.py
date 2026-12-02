"""Turn raw exceptions into short, friendly messages for the UI."""


def friendly_error(err: Exception) -> str:
    """Return a human-readable explanation for common failures."""
    text = f"{type(err).__name__} {err}".lower()

    if "rate limit" in text or "429" in text or "ratelimit" in text:
        return "Groq rate limit reached (free tier). Wait a minute and try again, or pick another model."
    if "audio" in text or "whisper" in text or "transcri" in text:
        return "Could not turn your recording into text. Record again (a few seconds, clear voice) or type the question."
    if "401" in text or "invalid api key" in text or "authentication" in text or "unauthorized" in text:
        return "Authentication failed. Check your keys in the .env file, then restart the app."
    if "model" in text and ("not found" in text or "decommissioned" in text or "does not exist" in text):
        return "This model is not available on Groq any more. Pick another model in the sidebar."
    if "connect" in text or "timeout" in text or "timed out" in text or "network" in text or "dns" in text:
        return "Network problem: could not reach Groq or Astra DB. Check your internet / firewall and try again."
    if "dataapi" in text or "astra" in text or "collection" in text:
        return "Astra DB problem. Check that the database is Active and the endpoint/token in .env are correct."
    return f"Something went wrong ({type(err).__name__}). Try again; if it keeps happening, check the terminal for details."
