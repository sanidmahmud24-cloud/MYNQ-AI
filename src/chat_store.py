"""Save and load conversations in a local JSON file, so they survive a page refresh or restart.

Each conversation belongs to one mode ("rag" or "chat"), so the two modes have separate histories.
The file lives in chat_history/ (ignored by git because chats can be private).
This is meant for ONE local user. If the app were shared, everyone would see the same chats.
"""

import json
import os
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

CHAT_FILE = Path(__file__).resolve().parent.parent / "chat_history" / "conversations.json"
MODES = ("rag", "chat")


def chat_file(user_key: str = "local") -> Path:
    """Each signed-in user has their own file; the local (no login) user keeps the original one."""
    if user_key == "local":
        return CHAT_FILE
    return CHAT_FILE.parent / f"u_{user_key}.json"


def load(user_key: str = "local") -> tuple[dict, dict, str]:
    """Return (conversations, active_by_mode, last_mode). Missing or damaged file -> empty."""
    empty_active = {m: None for m in MODES}
    try:
        data = json.loads(chat_file(user_key).read_text(encoding="utf-8"))
        conversations = data.get("conversations", {})
        if not isinstance(conversations, dict):
            return {}, empty_active, "rag"

        # Older files had no mode on a conversation: treat those as document chats.
        for conv in conversations.values():
            conv.setdefault("mode", "rag")

        active = dict(empty_active)
        saved_active = data.get("active")
        if isinstance(saved_active, dict):          # new format: {"rag": id, "chat": id}
            for m in MODES:
                cid = saved_active.get(m)
                if cid in conversations and conversations[cid]["mode"] == m:
                    active[m] = cid
        elif saved_active in conversations:         # old format: one id
            active[conversations[saved_active]["mode"]] = saved_active

        mode = data.get("mode") if data.get("mode") in MODES else "rag"
        return conversations, active, mode
    except (FileNotFoundError, ValueError, OSError, AttributeError, TypeError):
        return {}, empty_active, "rag"


def save(conversations: dict, active: dict, mode: str, user_key: str = "local") -> None:
    """Write everything to disk (to a temp file first, so a crash cannot corrupt the old one)."""
    try:
        target = chat_file(user_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                {"conversations": conversations, "active": active, "mode": mode},
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        os.replace(tmp, target)
    except OSError:
        pass  # saving is a convenience; never break the chat because of it


def history_from_display(display: list[dict]) -> list[BaseMessage]:
    """Turn the saved/displayed messages back into LangChain messages for the LLM."""
    messages: list[BaseMessage] = []
    for m in display:
        if m["role"] == "user":
            messages.append(HumanMessage(content=m["content"]))
        else:
            messages.append(AIMessage(content=m["content"]))
    return messages
