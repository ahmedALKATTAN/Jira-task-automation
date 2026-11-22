caffeinate -i ./.venv/bin/python -u -m app.jira_worker
caffeinate -i ./.venv/bin/python -u -m app.jira_worker
cd ~/Desktop/ai-smart-task/Jira-task-automation
source .venv/bin/activate
python -m uvicorn app.main:app --reload