"""The allowlist of tools the model may call, their JSON schemas, and a safe dispatcher.

Think of this like ASP.NET routing: the model asks for a tool by name, and only names
registered here can ever run.
"""

from collections.abc import Callable
from typing import Any

from app.tools.task_tools import VALID_STATUSES, ToolError, get_task_by_id, get_tasks

# Schemas sent to the model so it knows which tools exist and what arguments they take.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_tasks",
            "description": "List development tasks, optionally filtered by status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": [*VALID_STATUSES, "all"],
                        "description": "Filter by status. Use 'all' or omit for every task.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_task_by_id",
            "description": "Get full details of a single task by its numeric id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "integer", "description": "The task id, e.g. 101."}
                },
                "required": ["task_id"],
            },
        },
    },
]

TOOL_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "get_tasks": get_tasks,
    "get_task_by_id": get_task_by_id,
}

ALLOWED_ARGS: dict[str, set[str]] = {
    "get_tasks": {"status"},
    "get_task_by_id": {"task_id"},
}


def dispatch(name: str, arguments: Any) -> dict[str, Any]:
    """Run an allowlisted tool. Always returns {'ok': True, 'result': ...} or {'ok': False, 'error': ...}.

    Errors are returned (not raised) so the model can see what went wrong and try again.
    """
    if name not in TOOL_FUNCTIONS:
        return {"ok": False, "error": f"unknown tool {name!r}"}
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        return {"ok": False, "error": "arguments must be an object"}

    unexpected = set(arguments) - ALLOWED_ARGS[name]
    if unexpected:
        return {"ok": False, "error": f"unexpected arguments: {sorted(unexpected)}"}

    try:
        return {"ok": True, "result": TOOL_FUNCTIONS[name](**arguments)}
    except ToolError as exc:
        return {"ok": False, "error": str(exc)}
    except TypeError:
        return {"ok": False, "error": f"missing or invalid arguments for {name}"}
