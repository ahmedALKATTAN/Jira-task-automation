
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.agent import ask_agent
import asyncio
from app.comment_drafts import draft_jira_comment
from fastapi import HTTPException
from app.bug_analysis import analyze_jira_issue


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



class BugAnalysisRequest(BaseModel):
    issue_key: str = Field(
        min_length=3,
        max_length=30,
        description="Jira issue key, such as CLIMS-3801"
    )


@app.post("/jira/analyze")
async def analyze_bug(request: BugAnalysisRequest):
    result = await asyncio.to_thread(
        analyze_jira_issue,
        request.issue_key
    )

    if "error" in result:
        message = result["error"]

        if "Invalid" in message:
            status_code = 400
        elif "not found" in message.lower():
            status_code = 404
        else:
            status_code = 502

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return result



class JiraCommentDraftRequest(BaseModel):
    issue_key: str = Field(
        min_length=3,
        max_length=30,
        description="Jira issue key, e.g. CLIMS-3801"
    )


@app.post("/jira/draft-comment")
async def create_jira_comment_draft(
    request: JiraCommentDraftRequest
):
    result = await asyncio.to_thread(
        draft_jira_comment,
        request.issue_key
    )

    if "error" in result:
        message = result["error"]

        if "Invalid" in message:
            status_code = 400
        elif (
            "not found" in message.lower()
            or "access denied" in message.lower()
        ):
            status_code = 404
        else:
            status_code = 502

        raise HTTPException(
            status_code=status_code,
            detail=message,
        )

    return result

