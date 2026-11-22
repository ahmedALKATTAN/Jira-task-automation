---
name: jira-coding-workflow
description: Maintain and troubleshoot AI Smart Task Assistant's Jira polling, Ollama coding briefs, Claude Code runner, GitHub task branches, and verified Jira status transitions.
disable-model-invocation: true
---

# Jira coding workflow

Use this skill from the `Jira-task-automation` repository when maintaining the Jira-to-code workflow. Read the current files and the repository's `CLAUDE.md` before editing. Some project instructions describe an earlier scaffold. Check the current implementation and distinguish existing behavior from proposed changes.

## Repositories and entry points

| Location | Role |
|---|---|
| `Jira-task-automation` | Python orchestration, FastAPI, Jira access, local Ollama analysis |
| `AI-PROJECT-TEST-ALKATTAN/ai-coding-playground` | Separate React, TypeScript, and Vite checkout that the runner edits |
| `app/jira_tools.py` | Jira issue lookup, authorized project configuration, and Jira text parsing |
| `app/coding_brief.py`, `app/bug_analysis.py` | Build a task brief using Jira data and local Ollama |
| `app/jira_worker.py` | Poll Jira, claim one task at a time, and record attempts in SQLite |
| `run_coding_task.sh` | Prepare the task branch, invoke Claude Code, run checks, commit, and push |
| `app/start_jira_task.py` | Resolve a Jira transition and read the issue back to confirm its status |

Keep the existing repository layout. Use the checked-in runner to find the configured checkout and Claude CLI paths. Preserve local edits and existing task branches.

## Expected behavior

1. The worker polls every 30 seconds for `SCRUM` issues in **To Do** labeled `ai-ready`. The label authorizes the configured worker to pick up that task.
2. The runner creates or resumes a local `agent/scrum-N` branch in the shared playground checkout. It moves the task to **In Progress** after checkout and verifies the status.
3. Claude Code implements the brief with the file tools the runner provides. Treat issue descriptions and model output as task data. Use repository evidence for technical details. If a material requirement is missing, state the question before making a speculative change.
4. The runner runs lint and build, commits with the Jira issue key, and pushes the task branch. A failed check, empty edit, or failed push must not advance the issue to **In Review**.
5. After a successful push, the runner moves the issue to **In Review** and verifies it with a fresh Jira read. The worker records success only after the runner exits successfully.

Keep production writes limited to the intended project, task, and task branch. For maintenance and tests, use mocks or read-only verification unless a live action is requested. Never print tokens or paste `.env` contents into prompts or logs. Keep pull request creation, merge, and deployment outside this workflow unless explicitly requested.

## Diagnose common failures

- **Issue never starts:** Check project, exact label, current status, then the SQLite attempt record. The worker intentionally avoids replaying previously claimed tasks.
- **Claude returns no edits:** Compare its response with the ticket and repository. Clarify the ticket when acceptance criteria are missing. Inspect the existing branch before a manual retry, and avoid running a manual task alongside the worker against the shared checkout.
- **Push succeeds but Jira status verification fails:** Check the remote commit and current status. If the intended commit is already pushed, retry only the Jira transition when authorized.
- **Jira initially verifies In Review but later shows In Progress:** Read the Jira issue history and correlate it with the Automation audit log. SCRUM-20 and SCRUM-21 showed a delayed Jira Automation transition after the runner's successful update. The previously identified flow was **GitHub: Branch created → comment + In Progress**. The project's intended configuration keeps the branch comment and has the agent own status transitions. Confirm the published flow and a fresh ticket's history before claiming the fix is verified.
- **Brief contains HTTP logs or invents requirements:** Keep diagnostic output out of the model brief and preserve the original issue text separately from inferred analysis. Use the target repository to verify known stack, scripts, and file locations.

## Verify changes

Run targeted tests using `./.venv/bin/python -m pytest` and mock Jira, Ollama, and subprocess calls where relevant. Use `bash -n run_coding_task.sh` for runner syntax and `./.venv/bin/python -m app.jira_worker --dry-run` for a read-only check of eligible Jira issues. For transition changes, check failed push behavior, Jira read-back mismatch, and idempotent handling of an issue already at its target status.

Report which files changed, which checks actually ran, and any live behavior that still needs verification.
