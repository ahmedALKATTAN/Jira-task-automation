"""The agent: reads a user command and decides which tool to run.

Right now this is simple keyword matching. Later you can replace it
with an AI model that picks the tool.
"""

from app.tools import TOOLS


def handle(command):
    command = command.strip()

    if command.startswith("add "):
        task = TOOLS["add_task"](command[4:])
        return f"Added task #{task['id']}: {task['title']}"

    if command == "list":
        items = TOOLS["list_tasks"]()
        if not items:
            return "No tasks yet."
        return "\n".join(
            f"[{'x' if t['done'] else ' '}] #{t['id']} {t['title']}" for t in items
        )

    if command.startswith("done "):
        task = TOOLS["complete_task"](int(command[5:]))
        return f"Completed: {task['title']}" if task else "Task not found."

    return "Commands: add <title> | list | done <id> | quit"
