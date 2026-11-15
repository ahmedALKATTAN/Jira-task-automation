"""Read-only task tools. These are plain Python functions; the model never runs code itself."""

import json
from pathlib import Path
from typing import Any, get_args

from app.schemas import Task, TaskStatus

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"
VALID_STATUSES: tuple[str, ...] = get_args(TaskStatus)


class ToolError(Exception):
    """Raised when a tool receives invalid input or cannot find what was asked for."""


def load_tasks(path: Path = DATA_FILE) -> list[Task]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Task.model_validate(item) for item in raw]


def get_tasks(status: str | None = None, *, path: Path = DATA_FILE) -> list[dict[str, Any]]:
    """Return tasks, optionally filtered by status ('open', 'in_progress', 'done')."""
    if status is not None:
        if not isinstance(status, str):
            raise ToolError("status must be a string")
        status = status.strip().lower()
        if status in ("", "all"):
            status = None
        elif status not in VALID_STATUSES:
            raise ToolError(f"invalid status {status!r}; expected one of {list(VALID_STATUSES)}")

    tasks = load_tasks(path)
    return [t.model_dump() for t in tasks if status is None or t.status == status]


def get_task_by_id(task_id: int | str, *, path: Path = DATA_FILE) -> dict[str, Any]:
    """Return one task by its numeric id."""
    # Small models sometimes send "101" instead of 101; accept digit strings, reject anything else.
    if isinstance(task_id, bool):
        raise ToolError("task_id must be an integer")
    if isinstance(task_id, str) and task_id.strip().isdigit():
        task_id = int(task_id.strip())
    if not isinstance(task_id, int) or task_id <= 0:
        raise ToolError(f"task_id must be a positive integer, got {task_id!r}")

    for task in load_tasks(path):
        if task.id == task_id:
            return task.model_dump()
    raise ToolError(f"task {task_id} not found")
