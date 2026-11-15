
import asyncio
from ollama import chat

from app.tools import get_tasks

MODEL = "qwen3:4b"

SYSTEM_PROMPT = """
You are an AI Smart Task Assistant.

You help software developers manage tasks.

Rules:
- Always use get_tasks when answering questions about tasks.
- Never invent task information.
- You can explain and prioritize tasks.
- You cannot modify or delete tasks.
"""


def run_local_agent(question: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for _ in range(3):
        response = chat(
            model=MODEL,
            messages=messages,
            tools=[get_tasks],
            think=False,
        )

        messages.append(response.message)

        if not response.message.tool_calls:
            content = response.message.content or "No answer generated."
            # qwen3 can leak its reasoning ending in "</think>"; keep only the final answer.
            return content.split("</think>")[-1].strip()

        for tool_call in response.message.tool_calls:
            if tool_call.function.name != "get_tasks":
                result = "Unknown tool"
            else:
                try:
                    result = get_tasks(
                        **tool_call.function.arguments
                    )
                except (TypeError, ValueError) as error:
                    result = f"Tool error: {error}"

            messages.append({
                "role": "tool",
                "tool_name": tool_call.function.name,
                "content": str(result),
            })

    return "Agent reached its tool-call limit."


async def ask_agent(question: str) -> str:
    return await asyncio.to_thread(run_local_agent, question)
