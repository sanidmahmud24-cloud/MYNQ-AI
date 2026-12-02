"""Voice input: turn a recorded question into text with Groq's Whisper model (Bangla, English, ...).

The recording is sent to Groq (the same service that already writes the answers).
"""

from groq import Groq

from src import config

WHISPER_MODEL = "whisper-large-v3"

# What the user can pick in the UI -> language code for Whisper (None = detect automatically).
LANGUAGES = {"বাংলা (Bangla)": "bn", "English": "en", "Auto-detect": None}


def transcribe(audio_bytes: bytes, language: str | None = "bn") -> str:
    """Return the spoken words as text. Raises on failure (the UI shows a friendly message)."""
    if not config.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Add it to your .env file.")
    client = Groq(api_key=config.GROQ_API_KEY)
    kwargs = {"language": language} if language else {}
    result = client.audio.transcriptions.create(
        file=("question.wav", audio_bytes),
        model=WHISPER_MODEL,
        response_format="text",
        temperature=0.0,
        **kwargs,
    )
    # response_format="text" returns a plain string; other formats return an object with .text
    return (result if isinstance(result, str) else getattr(result, "text", "")).strip()
