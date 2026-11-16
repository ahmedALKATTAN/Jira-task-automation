
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.agent import ask_agent


app = FastAPI(title="AI Smart Task Assistant")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    answer: str


@app.get("/", include_in_schema=False)
def root():
    # Opening http://127.0.0.1:8000/ sends you straight to Swagger.
    return RedirectResponse(url="/docs")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    answer = await ask_agent(request.message)

    return ChatResponse(answer=answer)
