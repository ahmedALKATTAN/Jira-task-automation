"""Agent loop tests with a fake Ollama client: no network, no model download."""

import json

import httpx
import ollama
import pytest
from ollama import Message

from app.agent import AgentError, ModelUnavailableError, run_agent
from app.config import Settings

SETTINGS = Settings(_env_file=None, max_tool_calls=3)


def tool_reply(name, arguments):
    call = Message.ToolCall(function=Message.ToolCall.Function(name=name, arguments=arguments))
    return ollama.ChatResponse(message=Message(role="assistant", content="", tool_calls=[call]))


def text_reply(text):
    return ollama.ChatResponse(message=Message(role="assistant", content=text))


class FakeClient:
    """Returns pre-scripted replies and records every request it receives."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []

    def chat(self, **kwargs):
        # Copy the message list: the agent keeps appending to the same list after this call.
        self.requests.append({**kwargs, "messages": list(kwargs["messages"])})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def test_answers_directly_without_tools():
    client = FakeClient([text_reply("Hello!")])
    response = run_agent("hi", client=client, settings=SETTINGS)
    assert response.answer == "Hello!"
    assert response.tool_calls == []


def test_runs_tool_and_feeds_result_back():
    client = FakeClient([tool_reply("get_tasks", {"status": "open"}), text_reply("3 open tasks")])
    response = run_agent("open tasks?", client=client, settings=SETTINGS)

    assert response.answer == "3 open tasks"
    assert [(c.name, c.arguments, c.ok) for c in response.tool_calls] == [
        ("get_tasks", {"status": "open"}, True)
    ]
    # The second model request must include the real tool output.
    tool_msg = client.requests[1]["messages"][-1]
    assert tool_msg["role"] == "tool"
    assert tool_msg["tool_name"] == "get_tasks"
    ids = {t["id"] for t in json.loads(tool_msg["content"])["result"]}
    assert ids == {101, 103, 104}


def test_sends_tool_schemas_to_model():
    client = FakeClient([text_reply("ok")])
    run_agent("hi", client=client, settings=SETTINGS)
    names = [t["function"]["name"] for t in client.requests[0]["tools"]]
    assert names == ["get_tasks", "get_task_by_id"]


def test_tool_error_is_reported_to_model():
    client = FakeClient([tool_reply("get_task_by_id", {"task_id": 999}), text_reply("not found")])
    response = run_agent("task 999?", client=client, settings=SETTINGS)
    assert response.tool_calls[0].ok is False
    assert "not found" in client.requests[1]["messages"][-1]["content"]


def test_unknown_tool_is_not_executed():
    client = FakeClient([tool_reply("run_shell", {"cmd": "rm -rf /"}), text_reply("sorry")])
    response = run_agent("x", client=client, settings=SETTINGS)
    assert response.tool_calls[0].ok is False


def test_strips_leaked_reasoning():
    client = FakeClient([text_reply("Let me think... I called get_tasks.\n</think>\n\nAnswer here")])
    assert run_agent("x", client=client, settings=SETTINGS).answer == "Answer here"


def test_stops_after_max_tool_calls():
    client = FakeClient([tool_reply("get_tasks", {})] * 10)
    with pytest.raises(AgentError, match="3 tool calls"):
        run_agent("loop forever", client=client, settings=SETTINGS)
    assert len(client.requests) == 4


@pytest.mark.parametrize(
    "error",
    [
        ConnectionError("refused"),
        httpx.ConnectError("refused"),
        httpx.ReadTimeout("slow"),
        ollama.ResponseError("model 'qwen3:4b' not found", 404),
    ],
)
def test_model_failures_become_model_unavailable(error):
    client = FakeClient([error])
    with pytest.raises(ModelUnavailableError):
        run_agent("hi", client=client, settings=SETTINGS)
