"""Tools the agent can call. Each one wraps a function from tasks.py."""

from app import tasks

TOOLS = {
    "add_task": tasks.add_task,
    "list_tasks": tasks.list_tasks,
    "complete_task": tasks.complete_task,
}
