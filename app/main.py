
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from app.agent import ask_agent
import asyncio
from app.comment_drafts import draft_jira_comment
from fastapi import HTTPException
from app.bug_analysis import analyze_jira_issue
from app.memory_graph import ask_with_memory
from app.rag import ask_documentation
import time
from fastapi import Request
from app.observability import (
    record_event,
    new_request_id,
)

app = FastAPI(title="AI Smart Task Assistant")


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    request_id = new_request_id()
    start = time.perf_counter()

    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code

        response.headers["X-Request-ID"] = request_id
        return response

    finally:
        duration_ms = round(
            (time.perf_counter() - start) * 1000,
            2,
        )

        record_event(
            "http_request_completed",
            request_id=request_id,
            method=request.method,
            route=request.scope.get("route").path
            if request.scope.get("route")
            else "unmatched",
            status_code=status_code,
            duration_ms=duration_ms,
        )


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
        description="Jira issue key, such as CLIMS-3801 or SCRUM-1"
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
        description="Jira issue key, e.g. CLIMS-3801 or SCRUM-1"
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


from fastapi import Depends
from pydantic import ConfigDict

from app.approvals import (
    create_pending_draft,
    get_draft,
    decide_draft,
)
from app.reviewer_auth import require_reviewer


class ApproveDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Optional edited text, supplied by the reviewer.
    comment: str | None = Field(
        default=None,
        min_length=20,
        max_length=3000
    )


@app.post("/jira/pending-drafts")
async def create_pending_comment(
    request: JiraCommentDraftRequest,
    reviewer=Depends(require_reviewer),
):
    # Generate a draft using our Week 4 workflow.
    result = await asyncio.to_thread(
        draft_jira_comment,
        request.issue_key
    )

    if "error" in result:
        raise HTTPException(
            status_code=502,
            detail="Could not generate comment draft",
        )

    return await asyncio.to_thread(
        create_pending_draft,
        result["issue_key"],
        result["comment"],
    )


@app.get("/jira/pending-drafts/{draft_id}")
async def review_pending_comment(
    draft_id: str,
    reviewer=Depends(require_reviewer),
):
    try:
        return await asyncio.to_thread(
            get_draft, draft_id
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )


@app.post("/jira/pending-drafts/{draft_id}/approve")
async def approve_pending_comment(
    draft_id: str,
    request: ApproveDraftRequest,
    reviewer=Depends(require_reviewer),
):
    try:
        result = await asyncio.to_thread(
            decide_draft,
            draft_id,
            "approved",
            request.comment,
        )

        return {
            **result,
            "posted_to_jira": False,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )


@app.post("/jira/pending-drafts/{draft_id}/reject")
async def reject_pending_comment(
    draft_id: str,
    reviewer=Depends(require_reviewer),
):
    try:
        return await asyncio.to_thread(
            decide_draft,
            draft_id,
            "rejected",
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )


class MemoryChatRequest(BaseModel):
    thread_id: str = Field(
        min_length=1,
        max_length=100,
        description="Conversation ID, e.g. demo-001"
    )
    message: str = Field(
        min_length=1,
        max_length=4000
    )


@app.post("/chat/memory")
async def chat_with_memory(
    request: MemoryChatRequest,
    reviewer=Depends(require_reviewer),
):
    result = await asyncio.to_thread(
        ask_with_memory,
        request.message,
        request.thread_id,
    )

    return result



class DocumentationQuestion(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=2000
    )


@app.post("/docs/ask")
async def ask_technical_documentation(
    request: DocumentationQuestion,
    reviewer=Depends(require_reviewer),
):
    return await asyncio.to_thread(
        ask_documentation,
        request.question,
    )

from app.jira_board import JiraBoardError, get_board


@app.get("/jira/board")
async def read_jira_board(
    reviewer=Depends(require_reviewer),
):
    try:
        return await asyncio.to_thread(get_board)
    except JiraBoardError as error:
        raise HTTPException(
            status_code=502,
            detail=str(error),
        )
