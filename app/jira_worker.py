import argparse
import fcntl
import os
import re
import sqlite3
import subprocess
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
POLL_SECONDS = 30
JQL = 'project = SCRUM AND status = "To Do" AND labels = "ai-ready" ORDER BY created ASC'


def ready_issues():
    cloud_id = os.environ["JIRA_CLOUD_ID"]
    url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/search/jql"
    auth = (os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"])
    params = {"jql": JQL, "fields": "summary", "maxResults": 50}

    while True:
        response = requests.get(url, params=params, auth=auth, timeout=20)
        response.raise_for_status()
        page = response.json()

        for issue in page["issues"]:
            key = issue["key"]
            if re.fullmatch(r"SCRUM-[1-9][0-9]*", key):
                yield key

        next_token = page.get("nextPageToken")
        if not next_token:
            return
        params["nextPageToken"] = next_token


def run_issue(db, key):
    claim = db.execute(
        "INSERT OR IGNORE INTO runs (issue_key, result) VALUES (?, 'started')",
        (key,),
    )
    db.commit()
    if claim.rowcount == 0:
        return

    print(f"Starting {key}", flush=True)
    result = subprocess.run(
        ["bash", str(ROOT / "run_coding_task.sh"), key],
        cwd=ROOT,
        check=False,
    )
    outcome = "succeeded" if result.returncode == 0 else "failed"
    db.execute("UPDATE runs SET result = ? WHERE issue_key = ?", (outcome, key))
    db.commit()
    print(f"{key}: {outcome} (exit {result.returncode})", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")

    if args.dry_run:
        print("Eligible tasks:", ", ".join(ready_issues()) or "none")
        return

    state_dir = Path.home() / ".ai-smart-task-worker"
    state_dir.mkdir(exist_ok=True)

    with (state_dir / "worker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("The Jira worker is already running.")

        with sqlite3.connect(state_dir / "runs.sqlite3") as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS runs "
                "(issue_key TEXT PRIMARY KEY, result TEXT NOT NULL)"
            )
            print("Watching SCRUM for To Do tasks labeled ai-ready.", flush=True)

            while True:
                try:
                    for key in ready_issues():
                        run_issue(db, key)
                except requests.RequestException as error:
                    print(f"Jira search failed: {error}", flush=True)
                time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()