import argparse
import json
import os

import requests

from app.jira_tools import get_jira_issue


PREVIOUS_STATUS = {
    "In Progress": "To Do",
    "In Review": "In Progress",
}


def transition_issue(issue_key: str, target: str) -> None:
    issue = json.loads(get_jira_issue(issue_key))
    if "error" in issue:
        raise ValueError(issue["error"])

    current = issue["status"].strip()
    if current.casefold() == target.casefold():
        print(f"{issue_key} is already {target}.")
        return

    expected = PREVIOUS_STATUS[target]
    if current.casefold() != expected.casefold():
        raise ValueError(
            f"{issue_key} is {current}. Expected {expected} before moving to {target}."
        )

    cloud_id = os.environ["JIRA_CLOUD_ID"]
    auth = (os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"])
    url = (
        f"https://api.atlassian.com/ex/jira/{cloud_id}"
        f"/rest/api/3/issue/{issue_key}/transitions"
    )

    response = requests.get(url, auth=auth, timeout=20)
    response.raise_for_status()

    matches = [
        transition
        for transition in response.json()["transitions"]
        if transition["to"]["name"].strip().casefold() == target.casefold()
    ]

    if len(matches) != 1:
        raise ValueError(
            f"Expected one available transition to {target} for {issue_key}, "
            f"but Jira returned {len(matches)}. Check the workflow and permissions."
        )

    response = requests.post(
        url,
        auth=auth,
        json={"transition": {"id": matches[0]["id"]}},
        timeout=20,
    )
    response.raise_for_status()
    print(f"{issue_key} moved to {target}.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("issue_key")
    parser.add_argument("--target", required=True, choices=PREVIOUS_STATUS)
    args = parser.parse_args()

    try:
        transition_issue(args.issue_key.strip().upper(), args.target)
    except (KeyError, ValueError, requests.RequestException) as error:
        parser.exit(1, f"Jira transition failed: {error}\n")


if __name__ == "__main__":
    main()