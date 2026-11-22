import pytest
import requests
from fastapi.testclient import TestClient

from app import jira_board
from app.main import app
from app.reviewer_auth import require_reviewer


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JIRA_PROJECT_KEYS", "SCRUM")
    monkeypatch.setattr(jira_board, "_site_url", lambda: "https://jira.test")
    monkeypatch.setitem(app.dependency_overrides, require_reviewer, lambda: True)
    return TestClient(app)


def issue(key, status):
    return {
        "key": key,
        "fields": {
            "summary": "Example",
            "status": {"name": status},
            "issuetype": {"name": "Task"},
            "project": {"name": "Demo"},
            "assignee": {"displayName": "Dev One", "emailAddress": "dev@example.com"},
            "customfield_10020": [
                {"name": "Old", "state": "closed"},
                {"name": "Sprint 1", "state": "active"},
            ],
        },
    }


def test_requires_reviewer_token():
    assert TestClient(app).get("/jira/board").status_code == 401


def test_groups_every_page_and_hides_email(client, monkeypatch):
    def fake_get(path, params):
        if "nextPageToken" in params:
            return {"issues": [issue("SCRUM-2", "Blocked")]}
        return {"issues": [issue("SCRUM-1", "To Do")], "nextPageToken": "next"}

    monkeypatch.setattr(jira_board, "_get", fake_get)
    response = client.get("/jira/board")
    board = response.json()

    assert response.status_code == 200
    assert (board["project"], board["sprint"]) == ("Demo", "Sprint 1")
    assert {c["name"]: [i["key"] for i in c["issues"]] for c in board["columns"]} == {
        "To Do": ["SCRUM-1"],
        "In Progress": [],
        "In Review": [],
        "Done": [],
        "Blocked": ["SCRUM-2"],
    }
    assert "dev@example.com" not in response.text


def test_empty_sprint_keeps_columns(client, monkeypatch):
    monkeypatch.setattr(jira_board, "_get", lambda *args: {"issues": []})
    board = client.get("/jira/board").json()

    assert board["sprint"] is None
    assert [c["name"] for c in board["columns"]] == list(jira_board.COLUMNS)


def test_jira_401_is_not_reported_as_reviewer_401(client, monkeypatch):
    def fail(*args):
        response = requests.Response()
        response.status_code = 401
        raise requests.HTTPError(response=response)

    monkeypatch.setattr(jira_board, "_get", fail)
    response = client.get("/jira/board")

    assert response.status_code == 502
    assert response.json() == {"detail": "Jira request failed (HTTP 401)"}


def test_project_allowlist_is_enforced(client, monkeypatch):
    monkeypatch.setenv("JIRA_PROJECT_KEYS", "OTHER")
    monkeypatch.setattr(jira_board, "_get", lambda *args: pytest.fail("Jira was called"))

    assert client.get("/jira/board").status_code == 502
