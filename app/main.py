
from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.agent import ask_agent


app = FastAPI(title="AI Smart Task Assistant")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    answer: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    answer = await ask_agent(request.message)

    return ChatResponse(answer=answer)
