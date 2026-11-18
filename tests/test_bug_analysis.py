
import json
from types import SimpleNamespace

from app import bug_analysis


def test_jira_error_stops_analysis(monkeypatch):
    def fake_issue(issue_key):
        return json.dumps({"error": "Issue not found"})

    def fake_chat(**kwargs):
        raise AssertionError("Model should not be called")

    monkeypatch.setattr(
        bug_analysis, "get_jira_issue", fake_issue
    )
    monkeypatch.setattr(
        bug_analysis, "chat", fake_chat
    )

    result = bug_analysis.analyze_jira_issue("CLIMS-999")

    assert "error" in result


def test_structured_bug_analysis(monkeypatch):
    def fake_issue(issue_key):
        return json.dumps({
            "key": "CLIMS-123",
            "summary": "Login fails after role update",
            "description": "Some users cannot log in.",
            "status": "Open",
            "priority": "High",
            "assignee": "Unassigned",
        })

    fake_output = {
        "problem_summary": "Login failure after role update",
        "confirmed_facts": ["Some users cannot log in"],
        "possible_causes": ["Possibly stale permissions"],
        "debugging_steps": ["Reproduce the issue"],
        "suggested_fix": "Investigate permission refresh",
        "missing_information": ["Application logs"],
    }

    def fake_chat(**kwargs):
        return SimpleNamespace(
            message=SimpleNamespace(
                content=json.dumps(fake_output)
            )
        )

    monkeypatch.setattr(
        bug_analysis, "get_jira_issue", fake_issue
    )
    monkeypatch.setattr(
        bug_analysis, "chat", fake_chat
    )

    result = bug_analysis.analyze_jira_issue("CLIMS-123")

    assert result["issue_key"] == "CLIMS-123"
    assert result["problem_summary"]
    assert result["debugging_steps"]
    assert result["possible_causes"]
