"""Chat with the assistant in the terminal: python -m app.cli

The assistant remembers the conversation, so you can ask follow-up questions.
Commands:
  /reset   forget the conversation and start again
  quit     exit
"""

from ollama import ResponseError

from app.agent import chat_turn, new_conversation


def main() -> None:
    print("AI Smart Task Assistant")
    print("Ask about local tasks, Jira issues, or anything else.")
    print("Type /reset to start over, or quit to exit.\n")

    messages = new_conversation()

    while True:
        try:
            question = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question:
            continue
        if question.lower() in ("quit", "exit"):
            break
        if question == "/reset":
            messages = new_conversation()
            print("(conversation cleared)\n")
            continue

        print("assistant is thinking...")
        try:
            answer = chat_turn(messages, question)
        except ConnectionError:
            print("error: cannot reach Ollama. Is the Ollama app running?\n")
            continue
        except ResponseError as error:
            print(f"error from Ollama: {error.error}\n")
            continue

        print(f"assistant> {answer}\n")


if __name__ == "__main__":
    main()
