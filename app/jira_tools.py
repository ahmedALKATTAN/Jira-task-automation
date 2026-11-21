
import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()


PROJECT_KEY_PATTERN = r"[A-Z][A-Z0-9_]*"


def allowed_project_keys() -> list[str]:
    """Return the Jira projects this assistant may read.

    Configured in .env as a comma-separated list, for example:
        JIRA_PROJECT_KEYS=CLIMS,SCRUM
    Falls back to the older single JIRA_PROJECT_KEY setting.
    """
    raw = os.getenv("JIRA_PROJECT_KEYS") or os.getenv(
        "JIRA_PROJECT_KEY", "CLIMS"
    )
    keys = [key.strip().upper() for key in raw.split(",") if key.strip()]

    if not keys:
        raise ValueError("No Jira projects are configured")

    for key in keys:
        if not re.fullmatch(PROJECT_KEY_PATTERN, key):
            raise ValueError(f"Invalid Jira project key in config: {key}")

    return keys


def get_jira_tasks(project_key: str = "") -> str:
    """Read up to 10 recent Jira issues.

    Args:
        project_key: Optional Jira project key, for example CLIMS or SCRUM.
            Leave empty to list issues from all allowed projects.
    """
    try:
        allowed = allowed_project_keys()
    except ValueError as error:
        return json.dumps({"error": str(error)})

    project_key = project_key.strip().upper()

    if project_key and project_key not in allowed:
        return json.dumps({
            "error": "Jira project is not allowed",
            "allowed_projects": allowed,
        })

    projects = [project_key] if project_key else allowed

    cloud_id = os.environ["JIRA_CLOUD_ID"]
    email = os.environ["JIRA_EMAIL"]
    token = os.environ["JIRA_API_TOKEN"]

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
                    f"project in ({', '.join(projects)}) "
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
    """Retrieve one Jira issue by its key.

    Args:
        issue_key: Issue identifier, for example CLIMS-123 or SCRUM-1.
    """
    try:
        allowed = allowed_project_keys()
    except ValueError as error:
        return json.dumps({"error": str(error)})

    issue_key = issue_key.strip().upper()

    match = re.fullmatch(rf"({PROJECT_KEY_PATTERN})-[0-9]+", issue_key)

    if match is None:
        return json.dumps({
            "error": "Invalid issue key format; expected e.g. CLIMS-123"
        })

    # Only allow issues from the configured projects.
    if match.group(1) not in allowed:
        return json.dumps({
            "error": f"Project {match.group(1)} is not allowed",
            "allowed_projects": allowed,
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
