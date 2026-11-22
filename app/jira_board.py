"""Read-only snapshot of the active sprint for the dashboard board."""

import os
from functools import lru_cache

import requests

from app.jira_tools import allowed_project_keys

PROJECT = "SCRUM"
JQL = f"project = {PROJECT} AND sprint in openSprints() ORDER BY Rank ASC"
# The board configuration API needs a scope this token lacks, so the order lives here.
COLUMNS = ("To Do", "In Progress", "In Review", "Done")
SPRINT_FIELD = "customfield_10020"
FIELDS = f"summary,status,priority,assignee,labels,duedate,issuetype,project,{SPRINT_FIELD}"


class JiraBoardError(Exception):
    """An error whose message is safe to show in the browser."""


def _get(path: str, params: dict | None = None) -> dict:
    response = requests.get(
        f"https://api.atlassian.com/ex/jira/{os.environ['JIRA_CLOUD_ID']}/rest/api/3/{path}",
        auth=(os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"]),
        params=params,
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


@lru_cache(maxsize=1)
def _site_url() -> str:
    url = _get("serverInfo")["baseUrl"]
    if not url.startswith("https://"):
        raise ValueError("Unexpected Jira site URL")
    return url.rstrip("/")


def _search() -> list[dict]:
    params = {"jql": JQL, "fields": FIELDS, "maxResults": 100}
    issues = []

    while True:
        page = _get("search/jql", params)
        issues.extend(page["issues"])

        next_token = page.get("nextPageToken")
        if not next_token:
            return issues
        params = {**params, "nextPageToken": next_token}


def _card(issue: dict, site: str) -> dict:
    fields = issue["fields"]
    return {
        "key": issue["key"],
        "url": f"{site}/browse/{issue['key']}",
        "summary": fields["summary"],
        "status": fields["status"]["name"],
        "type": fields["issuetype"]["name"],
        "priority": (fields.get("priority") or {}).get("name"),
        # Display name only: email and account ID stay on the server.
        "assignee": (fields.get("assignee") or {}).get("displayName"),
        "labels": fields.get("labels") or [],
        "due_date": fields.get("duedate"),
    }


def get_board() -> dict:
    try:
        if PROJECT not in allowed_project_keys():
            raise JiraBoardError(f"Project {PROJECT} is not allowed")

        issues = _search()
        site = _site_url()
        cards = [_card(issue, site) for issue in issues]
    except requests.HTTPError as error:
        raise JiraBoardError(
            f"Jira request failed (HTTP {error.response.status_code})"
        ) from error
    except requests.RequestException as error:
        raise JiraBoardError("Could not reach Jira") from error
    except (KeyError, ValueError) as error:
        raise JiraBoardError("Jira settings or response are invalid") from error

    sprints = {
        sprint["name"]: None
        for issue in issues
        for sprint in issue["fields"].get(SPRINT_FIELD) or []
        if sprint.get("state") == "active"
    }
    # A status added to the workflow later gets its own column, so no card disappears.
    names = dict.fromkeys([*COLUMNS, *(card["status"] for card in cards)])

    return {
        "project": issues[0]["fields"].get("project", {}).get("name", PROJECT) if issues else PROJECT,
        "sprint": ", ".join(sprints) or None,
        "columns": [
            {"name": name, "issues": [card for card in cards if card["status"] == name]}
            for name in names
        ],
    }
