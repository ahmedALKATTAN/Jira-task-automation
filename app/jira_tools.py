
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
