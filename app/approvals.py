
import os
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_PATH = Path(
    os.getenv("APP_APPROVAL_DB", ".local/approvals.db")
)


def now_utc():
    return datetime.now(timezone.utc)


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row

    db.execute("""
        CREATE TABLE IF NOT EXISTS drafts (
            id TEXT PRIMARY KEY,
            issue_key TEXT NOT NULL,
            comment TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            decided_at TEXT
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            draft_id TEXT NOT NULL,
            action TEXT NOT NULL,
            decided_at TEXT NOT NULL
        )
    """)

    db.commit()
    return db


def as_dict(row):
    if row is None:
        raise ValueError("Draft not found")

    result = dict(row)

    if (
        result["status"] == "pending"
        and datetime.fromisoformat(
            result["expires_at"]
        ) <= now_utc()
    ):
        result["status"] = "expired"

    return result


def create_pending_draft(issue_key, comment):
    draft_id = str(uuid.uuid4())
    created = now_utc()

    with connect() as db:
        db.execute("""
            INSERT INTO drafts
            (id, issue_key, comment, status,
             created_at, expires_at, decided_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            draft_id,
            issue_key,
            comment,
            "pending",
            created.isoformat(),
            (created + timedelta(hours=24)).isoformat(),
            None,
        ))

    return get_draft(draft_id)


def get_draft(draft_id):
    with connect() as db:
        row = db.execute(
            "SELECT * FROM drafts WHERE id = ?",
            (draft_id,)
        ).fetchone()

        return as_dict(row)


def decide_draft(draft_id, action, edited_comment=None):
    if action not in ("approved", "rejected"):
        raise ValueError("Invalid decision")

    with connect() as db:
        # Acquire the write lock before checking the state.
        db.execute("BEGIN IMMEDIATE")

        row = db.execute(
            "SELECT * FROM drafts WHERE id = ?",
            (draft_id,)
        ).fetchone()

        draft = as_dict(row)

        if draft["status"] != "pending":
            raise ValueError(
                f"Draft is already {draft['status']}"
            )

        comment = draft["comment"]

        if action == "approved" and edited_comment is not None:
            comment = edited_comment.strip()

            if not 20 <= len(comment) <= 3000:
                raise ValueError("Invalid comment length")

        timestamp = now_utc().isoformat()

        db.execute("""
            UPDATE drafts
            SET status = ?, comment = ?, decided_at = ?
            WHERE id = ? AND status = 'pending'
        """, (action, comment, timestamp, draft_id))

        db.execute("""
            INSERT INTO decisions
            (draft_id, action, decided_at)
            VALUES (?, ?, ?)
        """, (draft_id, action, timestamp))

    return get_draft(draft_id)
