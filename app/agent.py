
from dotenv import load_dotenv
from agents import Agent, Runner

from app.tools import get_tasks


load_dotenv()


task_agent = Agent(
    name="Smart Task Assistant",
    instructions="""
    You are an AI assistant for software developers.

    Your responsibilities:
    - Help developers understand their tasks.
    - Use get_tasks when asked about task data.
    - Explain task priorities.
    - Suggest solutions based on task descriptions.

    Rules:
    - Never invent task information.
    - Do not claim you modified any task.
    - If information is missing, explain that.
    - Keep answers clear and practical.
    """,
    tools=[get_tasks],
)


async def ask_agent(message: str) -> str:
    result = await Runner.run(
        task_agent,
        message
    )

    return str(result.final_output)
