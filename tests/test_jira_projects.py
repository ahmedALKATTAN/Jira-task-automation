import json

import pytest

import app.jira_tools as jira_tools


@pytest.fixture(autouse=True)
def jira_env(monkeypatch):
    monkeypatch.setenv("JIRA_PROJECT_KEYS", "CLIMS, scrum")
    monkeypatch.setenv("JIRA_CLOUD_ID", "fake-cloud")
    monkeypatch.setenv("JIRA_EMAIL", "dev@example.com")
    monkeypatch.setenv("JIRA_API_TOKEN", "fake-token")


class FakeResponse:
    def __init__(self, payload):
        self.status_code = 200
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_allowed_projects_are_parsed_and_uppercased():
    assert jira_tools.allowed_project_keys() == ["CLIMS", "SCRUM"]


def test_falls_back_to_single_project_key(monkeypatch):
    monkeypatch.delenv("JIRA_PROJECT_KEYS")
    monkeypatch.setenv("JIRA_PROJECT_KEY", "CLIMS")

    assert jira_tools.allowed_project_keys() == ["CLIMS"]


def test_invalid_project_in_config_is_reported(monkeypatch):
    monkeypatch.setenv("JIRA_PROJECT_KEYS", "CLIMS,bad key")

    result = json.loads(jira_tools.get_jira_issue("CLIMS-1"))

    assert "Invalid Jira project key" in result["error"]


def test_issue_from_second_project_is_fetched(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        return FakeResponse({
            "key": "SCRUM-1",
            "fields": {"summary": "First scrum issue"},
        })

    monkeypatch.setattr(jira_tools.requests, "get", fake_get)

    result = json.loads(jira_tools.get_jira_issue("scrum-1"))

    assert result["key"] == "SCRUM-1"
    assert calls[0].endswith("/issue/SCRUM-1")


def test_issue_from_unlisted_project_is_blocked(monkeypatch):
    def fail_get(*args, **kwargs):
        raise AssertionError("Jira must not be called")

    monkeypatch.setattr(jira_tools.requests, "get", fail_get)

    result = json.loads(jira_tools.get_jira_issue("HR-7"))

    assert result["error"] == "Project HR is not allowed"
    assert result["allowed_projects"] == ["CLIMS", "SCRUM"]


@pytest.mark.parametrize("bad_key", ["SCRUM", "SCRUM-", "1-SCRUM", "SCRUM-1 OR x"])
def test_malformed_issue_key_is_rejected(bad_key):
    result = json.loads(jira_tools.get_jira_issue(bad_key))

    assert "Invalid issue key format" in result["error"]


def _capture_jql(monkeypatch):
    sent = {}

    def fake_post(url, **kwargs):
        sent["jql"] = kwargs["json"]["jql"]
        return FakeResponse({"issues": []})

    monkeypatch.setattr(jira_tools.requests, "post", fake_post)
    return sent


def test_task_list_covers_all_allowed_projects(monkeypatch):
    sent = _capture_jql(monkeypatch)

    jira_tools.get_jira_tasks()

    assert sent["jql"].startswith("project in (CLIMS, SCRUM)")


def test_task_list_for_one_project(monkeypatch):
    sent = _capture_jql(monkeypatch)

    jira_tools.get_jira_tasks("scrum")

    assert sent["jql"].startswith("project in (SCRUM)")


def test_task_list_for_unlisted_project_is_blocked(monkeypatch):
    def fail_post(*args, **kwargs):
        raise AssertionError("Jira must not be called")

    monkeypatch.setattr(jira_tools.requests, "post", fail_post)

    result = json.loads(jira_tools.get_jira_tasks("HR"))

    assert result["error"] == "Jira project is not allowed"
