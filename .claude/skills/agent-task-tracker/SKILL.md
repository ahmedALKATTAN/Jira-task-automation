---
name: agent-task-tracker
description: Keep the Agent Tasks dashboard working when changing the Jira worker, coding runner, run history, agent branches or commit messages. Use before editing app/jira_worker.py or run_coding_task.sh, or when the dashboard shows a wrong task status.
---

# Agent task tracker: backend side

The Agent Tasks dashboard lives in a separate repo, `../ai-smart-task-ui`. It has no FastAPI endpoint.
Its Vite plugin, `server/agentRuns.mjs`, reads what this repo's worker and runner leave on disk.
Changes to the values below can therefore break the dashboard while this repo's tests still pass.

## Contract the dashboard depends on

| What | Current value | Set in |
|---|---|---|
| History database | `~/.ai-smart-task-worker/runs.sqlite3` | `app/jira_worker.py` |
| Table | `runs(issue_key, result)` | `app/jira_worker.py` |
| Result values | `started`, `succeeded`, `failed` | `app/jira_worker.py` |
| Issue key | `SCRUM-<number>` | `app/jira_worker.py`, `run_coding_task.sh` |
| Target checkout | the `playground` variable | `run_coding_task.sh` |
| Branch | `agent/scrum-<number>`, compared to `origin/main` | `run_coding_task.sh` |
| Commit subject | `SCRUM-<number> Implement Jira task` | `run_coding_task.sh` |

## When changing the worker or runner

1. Check whether the change affects a row in the table. Adding a column is safe. Renaming or removing
   a column, value, path or pattern is not.
2. If it does, tell the user which UI change is needed. Edit the UI repo only when they ask.
3. Update this table in the same change.
4. Record `succeeded` only after the push and the verified move to In Review.

## When the dashboard looks wrong

- **Pushed, no worker record:** usually the runner was started by hand, so no row was written.
- **Started for a long time:** the run is working or was interrupted. Check the process before concluding.
- **Finished, but Jira differs:** the dashboard shows recorded history, not live Jira.
- **Failed, even though code was pushed:** the worker result takes priority. The Jira move may have failed.

Inspect read-only with `sqlite3 -readonly ~/.ai-smart-task-worker/runs.sqlite3 'select * from runs'`.

## Safety

- Do not edit or delete history rows to correct the display. A deleted row lets the worker run that task again.
- Do not start the worker, run the runner, push or change Jira status to test the dashboard.
- Never expose `.env` values or credentialed remote URLs to the dashboard.
