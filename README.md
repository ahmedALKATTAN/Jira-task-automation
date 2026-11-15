# AI Smart Task Assistant

A local Python AI agent that answers questions about development tasks.
The model (`qwen3:4b` in Ollama) chooses a tool, Python runs it, and the model answers from the real result.
No API key and no internet connection are needed.

```
you -> FastAPI /chat -> agent loop -> Ollama (qwen3:4b)
                             |  model asks for a tool
                             v
                  tools/registry.py (allowlist) -> task_tools.py -> data/tasks.json
```

## Setup (macOS, once)

```bash
cd ai-smart-task
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama pull qwen3:4b      # skip if `ollama list` already shows it
```

## Run the API

```bash
source .venv/bin/activate
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs, choose `POST /chat` -> "Try it out", and send:

```json
{ "message": "Show me all open tasks and their priorities." }
```

Or use curl:

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Show me all open tasks and their priorities."}'
```

The response has a `tool_calls` field that shows which tools the model actually ran.

## Run in the terminal

```bash
python -m app.cli
```

## Tests

The tests use a fake model, so they run without Ollama.

```bash
python -m pytest -q
```

## Project layout

| Path | Role |
|---|---|
| `app/main.py` | FastAPI routes (`/health`, `/chat`) |
| `app/agent.py` | Agent loop: model -> tool -> model, with a tool-call limit |
| `app/tools/registry.py` | The tools the model is allowed to call, their schemas, and dispatch |
| `app/tools/task_tools.py` | Read-only tools: `get_tasks`, `get_task_by_id` |
| `app/schemas.py` | Pydantic request and response models |
| `app/config.py` | Settings from `.env` |
| `app/data/tasks.json` | Fictional sample tasks |
