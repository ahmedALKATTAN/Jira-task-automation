
import os
import secrets

from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader

load_dotenv()

reviewer_header = APIKeyHeader(
    name="X-Reviewer-Token",
    auto_error=False
)


def require_reviewer(
    token: str | None = Depends(reviewer_header)
):
    expected = os.getenv("APP_REVIEWER_TOKEN", "")

    if (
        not expected
        or not token
        or not secrets.compare_digest(token, expected)
    ):
        raise HTTPException(
            status_code=401,
            detail="Reviewer authentication required",
        )

    return True
