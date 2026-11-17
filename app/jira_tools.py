
import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()


def get_jira_tasks() -> str:
    """Read up to 10 recent issues from the configured Jira project."""

    cloud_id = os.environ["JIRA_CLOUD_ID"]
    email = os.environ["JIRA_EMAIL"]
    token = os.environ["JIRA_API_TOKEN"]
    project = os.getenv("JIRA_PROJECT_KEY", "CLIMS")

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", project):
        return json.dumps({"error": "Invalid Jira project key"})

    url = (
        f"https://api.atlassian.com/ex/jira/"
        f"{cloud_id}/rest/api/3/search/jql"
    )

    try:
        response = requests.post(
            url,
            auth=(email, token),
            headers={
                "Accept": "application/json"
            },
            json={
                "jql": (
                    f"project = {project} "
                    "ORDER BY updated DESC"
                ),
                "maxResults": 10,
                "fields": [
                    "summary",
                    "status",
                    "priority"
                ]
            },
            timeout=20,
        )

        print("[JIRA] HTTP status:", response.status_code)
        response.raise_for_status()

        issues = response.json().get("issues", [])

        result = [
            {
                "key": issue["key"],
                "summary": issue["fields"]["summary"],
                "status": issue["fields"]["status"]["name"],
                "priority": (
                    issue["fields"].get("priority") or {}
                ).get("name", "Not set"),
            }
            for issue in issues
        ]

        print(f"[JIRA TOOL] Retrieved {len(result)} issues")

        return json.dumps({
            "issues": result,
            "returned_count": len(result),
            "note": "Limited to the first 10 matching issues."
        })

    except requests.HTTPError as error:
        status = error.response.status_code
        return json.dumps({
            "error": "Jira API request failed",
            "status": status
        })

    except requests.RequestException:
        return json.dumps({
            "error": "Could not reach Jira"
        })

def adf_to_text(node) -> str:
    """Convert basic Jira rich-text content into readable text."""
    if node is None:
        return ""

    if isinstance(node, str):
        return node

    if isinstance(node, list):
        return "\n".join(adf_to_text(item) for item in node)

    if not isinstance(node, dict):
        return ""

    if node.get("type") == "text":
        return node.get("text", "")

    if node.get("type") == "hardBreak":
        return "\n"

    children = node.get("content", [])

    text = "".join(
        adf_to_text(child)
        for child in children
    )

    if node.get("type") in (
        "paragraph", "heading", "listItem"
    ):
        return text + "\n"

    return text


def get_jira_issue(issue_key: str) -> str:
    """Retrieve one CLIMS Jira issue by its key.

    Args:
        issue_key: Issue identifier, for example CLIMS-123.
    """
    project = os.getenv(
        "JIRA_PROJECT_KEY", "CLIMS"
    ).strip().upper()

    issue_key = issue_key.strip().upper()

    # Only allow issues from our configured project.
    pattern = rf"{re.escape(project)}-[0-9]+"

    if not re.fullmatch(pattern, issue_key):
        return json.dumps({
            "error": "Invalid or unauthorized issue key"
        })

    cloud_id = os.environ["JIRA_CLOUD_ID"]
    email = os.environ["JIRA_EMAIL"]
    token = os.environ["JIRA_API_TOKEN"]

    url = (
        "https://api.atlassian.com/ex/jira/"
        f"{cloud_id}/rest/api/3/issue/{issue_key}"
    )

    try:
        response = requests.get(
            url,
            auth=(email, token),
            headers={"Accept": "application/json"},
            params={
                "fields": (
                    "summary,description,status,"
                    "priority,assignee"
                )
            },
            timeout=20,
        )

        print(
            f"[JIRA ISSUE] {issue_key}: "
            f"HTTP {response.status_code}"
        )

        if response.status_code in (403, 404):
            return json.dumps({
                "error": "Issue not found or access denied"
            })

        response.raise_for_status()

        issue = response.json()
        fields = issue["fields"]

        return json.dumps({
            "key": issue["key"],
            "summary": fields.get("summary", ""),
            "description": adf_to_text(
                fields.get("description")
            ).strip(),
            "status": (
                fields.get("status") or {}
            ).get("name", "Unknown"),
            "priority": (
                fields.get("priority") or {}
            ).get("name", "Not set"),
            "assignee": (
                fields.get("assignee") or {}
            ).get("displayName", "Unassigned"),
        })

    except requests.HTTPError as error:
        return json.dumps({
            "error": "Jira API request failed",
            "status": error.response.status_code,
        })

    except requests.RequestException:
        return json.dumps({
            "error": "Could not reach Jira"
        })
