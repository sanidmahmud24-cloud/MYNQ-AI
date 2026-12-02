"""Phase 3: Standard Chat Mode in the terminal (no documents, no UI).

Run:  python chat_cli.py
Type a question and press Enter. Type 'exit' to quit.
"""

import warnings

warnings.filterwarnings("ignore")

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from src import config
from src.llm import get_llm

SYSTEM_PROMPT = "You are MyNQ AI, a helpful and concise assistant."


def main() -> None:
    llm = get_llm()
    history = []  # list of HumanMessage / AIMessage

    print(f"MyNQ AI - standard chat (model: {config.DEFAULT_MODEL})")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            question = input("You: ").strip()
        except EOFError:
            break
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue

        history.append(HumanMessage(content=question))

        # Send only the last few messages to save tokens.
        recent = history[-config.HISTORY_MESSAGES:]
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + recent

        try:
            reply = llm.invoke(messages)
        except Exception as err:
            print(f"[error] {type(err).__name__}: {str(err)[:200]}\n")
            history.pop()  # drop the question that failed
            continue

        history.append(AIMessage(content=reply.content))
        print(f"Bot: {reply.content.strip()}\n")


if __name__ == "__main__":
    main()
