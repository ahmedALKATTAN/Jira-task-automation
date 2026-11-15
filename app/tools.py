
import json
from typing import Literal

from agents import function_tool
from app.tasks import tasks


@function_tool
def get_tasks(
    status: Literal["Open", "In Progress", "Done", "All"]
) -> str:
    """Retrieve development tasks filtered by status.

    Args:
        status: The task status to retrieve.
    """
    print(f"[TOOL] get_tasks called with status={status}")

    if status == "All":
        result = tasks
    else:
        result = [
            task for task in tasks
            if task["status"] == status
        ]

    return json.dumps(result)
