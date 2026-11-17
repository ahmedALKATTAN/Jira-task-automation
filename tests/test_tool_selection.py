
import json

from app import agent


def test_local_task_tool():
    result = json.loads(
        agent.execute_tool(
            "get_tasks",
            {"status": "open"}
        )
    )

    assert isinstance(result, list)
    assert all(
        item["status"] == "Open"
        for item in result
    )


def test_single_jira_issue_selection(monkeypatch):
    called = []

    def fake_get_jira_issue(issue_key: str) -> str:
        called.append(issue_key)
        return json.dumps({"key": issue_key})

    monkeypatch.setitem(
        agent.AVAILABLE_TOOLS,
        "get_jira_issue",
        fake_get_jira_issue
    )

    result = json.loads(
        agent.execute_tool(
            "get_jira_issue",
            {"issue_key": "clims-123"}
        )
    )

    assert called == ["CLIMS-123"]
    assert result["key"] == "CLIMS-123"


def test_missing_jira_key():
    result = json.loads(
        agent.execute_tool(
            "get_jira_issue",
            {}
        )
    )

    assert "error" in result


def test_unknown_tool():
    result = json.loads(
        agent.execute_tool(
            "delete_jira_issue",
            {"issue_key": "CLIMS-123"}
        )
    )

    assert "error" in result


def test_invalid_local_status():
    result = json.loads(
        agent.execute_tool(
            "get_tasks",
            {"status": "Unknown"}
        )
    )

    assert "error" in result
