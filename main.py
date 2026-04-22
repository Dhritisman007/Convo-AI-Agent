from __future__ import annotations

from autostream_agent import AutoStreamAgent


def main() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    agent = AutoStreamAgent()
    print(
        "AutoStream agent ready. Ask about pricing, plans, support, or tell me you want to try a plan."
    )
    print("Type 'exit' to quit.\n")

    while True:
        user_message = input("You: ").strip()
        if not user_message:
            continue
        if user_message.lower() in {"exit", "quit"}:
            print("Agent: Thanks for stopping by.")
            break

        response = agent.reply(user_message)
        print(f"Agent: {response}\n")


if __name__ == "__main__":
    main()
