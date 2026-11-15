"""Terminal chat: python -m app.cli"""

from app.agent import AgentError, run_agent


def main() -> None:
    print("AI Smart Task Assistant (type 'quit' to exit)")
    while True:
        try:
            message = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() in ("quit", "exit"):
            break
        if not message:
            continue
        try:
            response = run_agent(message)
        except AgentError as exc:
            print(f"error: {exc}")
            continue
        for call in response.tool_calls:
            print(f"  [tool] {call.name}({call.arguments}) ok={call.ok}")
        print(f"assistant> {response.answer}")


if __name__ == "__main__":
    main()
