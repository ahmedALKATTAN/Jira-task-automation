"""FastAPI entry point. Routes stay thin: they validate input and delegate to the agent."""

import logging

from fastapi import FastAPI, HTTPException

from app import agent
from app.schemas import ChatRequest, ChatResponse

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AI Smart Task Assistant", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    # Deliberately does not call the model, so it stays fast and works even if Ollama is down.
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        return agent.run_agent(request.message)
    except agent.ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except agent.AgentError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
