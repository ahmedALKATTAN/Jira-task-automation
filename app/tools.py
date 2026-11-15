
import json
from typing import Literal

from app.tasks import tasks


def get_tasks(
    status: Literal["Open", "In Progress", "Done", "All"]
) -> str:
    """Get development tasks filtered by status.

    Args:
        status: Task status to filter by.
    """
    print(f"[TOOL CALLED] get_tasks: {status}")

    # The model may send "open" instead of "Open", so compare case-insensitively.
    wanted = status.strip().lower()
    print(f"[TOOL CALLED] wanted: {  wanted}")

    if wanted == "all":
        result = tasks
    else:
        result = [
            task for task in tasks
            if task["status"].lower() == wanted
        ]
    print(f"[TOOL CALLED] wanted: {  wanted}")
    print(f"pppppppppplt: {result}")
    return json.dumps(result)
