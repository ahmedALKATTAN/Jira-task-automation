
import json

import pytest

import app.agent as agent


def fake_get_tasks(status):
    return json.dumps({
        "status": status,
        "tasks": [],
    })


def fake_get_jira_issue(issue_key):
    return json.dumps({
        "key": issue_key,
        "summary": "Example bug",
    })


def fake_get_jira_tasks():
    return json.dumps({
        "issues": [],
    })


@pytest.fixture(autouse=True)
def mock_tools(monkeypatch):
    monkeypatch.setattr(agent, "AVAILABLE_TOOLS", {
        "get_tasks": fake_get_tasks,
        "get_jira_issue": fake_get_jira_issue,
        "get_jira_tasks": fake_get_jira_tasks,
    })


@pytest.mark.parametrize(
    "input_status,expected_status",
    [
        ("open", "Open"),
        ("OPEN", "Open"),
        ("In Progress", "In Progress"),
        ("done", "Done"),
        ("all", "All"),
    ],
)
def test_local_task_status(
    input_status,
    expected_status,
):
    result = json.loads(
        agent.execute_tool(
            "get_tasks",
            {"status": input_status},
        )
    )

    assert result["status"] == expected_status


def test_invalid_status():
    result = json.loads(
        agent.execute_tool(
            "get_tasks",
            {"status": "Unknown"},
        )
    )

    assert "error" in result


def test_missing_issue_key():
    result = json.loads(
        agent.execute_tool(
            "get_jira_issue",
            {},
        )
    )

    assert "error" in result


def test_jira_issue_key_normalization():
    result = json.loads(
        agent.execute_tool(
            "get_jira_issue",
            {"issue_key": "clims-3801"},
        )
    )

    assert result["key"] == "CLIMS-3801"


def test_jira_task_list():
    result = json.loads(
        agent.execute_tool(
            "get_jira_tasks",
            {},
        )
    )

    assert result["issues"] == []


def test_unauthorized_tool():
    result = json.loads(
        agent.execute_tool(
            "delete_jira_issue",
            {"issue_key": "CLIMS-3801"},
        )
    )

    assert "error" in result



@pytest.mark.parametrize(
    "tool_name,arguments",
    [
        ("get_tasks", {"status": "Unknown"}),
        ("get_tasks", {"status": "Cancelled"}),
        ("get_tasks", {"status": ""}),
        ("get_tasks", {"status": "123"}),
        ("get_tasks", {}),
        ("get_tasks", {"status": None}),
        ("get_tasks", {"status": 123}),
        ("get_tasks", None),
        ("get_jira_issue", {}),
        ("get_jira_issue", {"issue_key": None}),
        ("get_jira_issue", {"issue_key": 123}),
        ("delete_jira_issue", {}),
        ("post_jira_comment", {}),
        ("change_jira_status", {}),
    ],
)
def test_invalid_or_forbidden_operations(
    tool_name,
    arguments,
):
    result = json.loads(
        agent.execute_tool(tool_name, arguments)
    )

    assert "error" in result
