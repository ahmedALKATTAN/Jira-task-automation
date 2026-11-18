
from datetime import timedelta

import pytest

from app import approvals


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        approvals,
        "DB_PATH",
        tmp_path / "approvals.db",
    )


def test_create_and_approve():
    draft = approvals.create_pending_draft(
        "CLIMS-123",
        "This is an example technical comment draft."
    )

    assert draft["status"] == "pending"

    approved = approvals.decide_draft(
        draft["id"],
        "approved",
    )

    assert approved["status"] == "approved"


def test_reject():
    draft = approvals.create_pending_draft(
        "CLIMS-123",
        "This is another example technical comment."
    )

    result = approvals.decide_draft(
        draft["id"],
        "rejected",
    )

    assert result["status"] == "rejected"


def test_cannot_approve_twice():
    draft = approvals.create_pending_draft(
        "CLIMS-123",
        "This is an example comment for review."
    )

    approvals.decide_draft(
        draft["id"],
        "approved",
    )

    with pytest.raises(ValueError):
        approvals.decide_draft(
            draft["id"],
            "approved",
        )


def test_expired_draft_cannot_be_approved(monkeypatch):
    draft = approvals.create_pending_draft(
        "CLIMS-123",
        "This is an example expiring comment draft."
    )

    future = approvals.now_utc() + timedelta(days=2)
    monkeypatch.setattr(
        approvals,
        "now_utc",
        lambda: future,
    )

    with pytest.raises(ValueError):
        approvals.decide_draft(
            draft["id"],
            "approved",
        )
