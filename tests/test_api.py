import pytest
from fastapi.testclient import TestClient

from app import agent, main
from app.schemas import ChatResponse, ToolCallRecord

client = TestClient(main.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_returns_agent_response(monkeypatch):
    def fake_run_agent(message):
        return ChatResponse(
            answer=f"echo: {message}",
            model="fake",
            tool_calls=[ToolCallRecord(name="get_tasks", arguments={}, ok=True)],
        )

    monkeypatch.setattr(agent, "run_agent", fake_run_agent)
    response = client.post("/chat", json={"message": "open tasks?"})
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "echo: open tasks?"
    assert body["tool_calls"][0]["name"] == "get_tasks"


@pytest.mark.parametrize("payload", [{}, {"message": ""}, {"message": "x" * 2001}, {"msg": "hi"}])
def test_chat_rejects_invalid_input(payload):
    assert client.post("/chat", json=payload).status_code == 422


@pytest.mark.parametrize(
    ("error", "status"),
    [(agent.ModelUnavailableError("down"), 503), (agent.AgentError("loop"), 502)],
)
def test_chat_maps_agent_errors(monkeypatch, error, status):
    def failing(message):
        raise error

    monkeypatch.setattr(agent, "run_agent", failing)
    response = client.post("/chat", json={"message": "hi"})
    assert response.status_code == status
    assert response.json()["detail"] == str(error)
