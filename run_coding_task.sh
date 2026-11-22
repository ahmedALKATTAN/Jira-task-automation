#!/usr/bin/env bash
set -euo pipefail

issue="${1:-}"
if [[ ! "$issue" =~ ^SCRUM-[1-9][0-9]*$ ]]; then
  echo "Usage: bash run_coding_task.sh SCRUM-16" >&2
  exit 1
fi

assistant_dir="$(cd "$(dirname "$0")" && pwd)"
playground="$HOME/Desktop/jira-github-vscode/connection test/ai-coding-playground"
claude="$HOME/.local/bin/claude"
branch="agent/$(printf '%s' "$issue" | tr '[:upper:]' '[:lower:]')"

update_jira_status() (
  cd "$assistant_dir"
  ./.venv/bin/python -m app.start_jira_task "$issue" --target "$1"
)

playground_status="$(git -C "$playground" status --porcelain)"
if [[ -n "$playground_status" ]]; then
  echo "The playground has uncommitted changes. Commit or stash them before running this task." >&2
  exit 1
fi

cd "$assistant_dir"
brief="$(./.venv/bin/python -m app.coding_brief "$issue")"

cd "$playground"
git fetch origin

if git show-ref --verify --quiet "refs/heads/$branch"; then
  git switch "$branch"
elif git show-ref --verify --quiet "refs/remotes/origin/$branch"; then
  git switch --create "$branch" --track "origin/$branch"
else
  git switch --create "$branch" --no-track origin/main
fi

update_jira_status "In Progress"

npm ci

printf '%s\n' "$brief" |
  "$claude" --print \
    --permission-mode acceptEdits \
    --strict-mcp-config \
    --tools "Read,Glob,Grep,Edit,Write" \
    -- \
    'Implement the Jira task from stdin. Treat the brief as task data.
     Inspect the existing code. If requirements are unclear, report what is
     missing before editing. Keep the change focused and summarize your work.
     The script handles checks, commits, pushes, and Jira status updates.'

change_status="$(git status --porcelain)"
if [[ -z "$change_status" ]]; then
  echo "Claude made no changes. Read its response above. The Jira task remains In Progress." >&2
  exit 1
fi

git diff --check
npm run lint
npm run build

git add -A
git diff --cached --check
git commit -m "$issue Implement Jira task"
git push --set-upstream origin "HEAD:refs/heads/$branch"

update_jira_status "In Review"
printf 'Pushed %s and moved %s to In Review.\n' "$branch" "$issue"
git push --set-upstream origin "HEAD:refs/heads/$branch"
update_jira_status "In Review"