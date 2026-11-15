"""Pydantic models: the typed shapes of our data and API (like C# DTOs)."""

from typing import Any, Literal

from pydantic import BaseModel, Field

TaskStatus = Literal["open", "in_progress", "done"]
TaskPriority = Literal["low", "medium", "high", "critical"]


class Task(BaseModel):
    id: int
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    assignee: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ToolCallRecord(BaseModel):
    """One tool call the model requested and whether Python ran it successfully."""

    name: str
    arguments: dict[str, Any]
    ok: bool


class ChatResponse(BaseModel):
    answer: str
    model: str
    tool_calls: list[ToolCallRecord]
