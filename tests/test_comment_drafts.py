
import json
from types import SimpleNamespace

from app import comment_drafts


def test_jira_error_stops_comment_generation(monkeypatch):
    def fake_analysis(issue_key):
        return {"error": "Issue not found"}

    def fake_chat(**kwargs):
        raise AssertionError("Model must not be called")

    monkeypatch.setattr(
        comment_drafts,
        "analyze_jira_issue",
        fake_analysis
    )
    monkeypatch.setattr(
        comment_drafts,
        "chat",
        fake_chat
    )

    result = comment_drafts.draft_jira_comment("CLIMS-999")

    assert "error" in result


def test_generates_draft_without_posting(monkeypatch):
    def fake_analysis(issue_key):
        return {
            "issue_key": "CLIMS-123",
            "problem_summary": "A login problem was reported",
            "confirmed_facts": ["Login sometimes fails"],
            "possible_causes": ["Possibly stale permissions"],
            "debugging_steps": ["Check application logs"],
            "suggested_fix": "Investigate permission refresh",
            "missing_information": ["Reproduction steps"],
        }

    fake_output = {
        "comment": (
            "The issue requires investigation. "
            "Please reproduce the behavior and check "
            "the application logs before proposing a fix."
        ),
        "needs_review": True,
    }

    def fake_chat(**kwargs):
        return SimpleNamespace(
            message=SimpleNamespace(
                content=json.dumps(fake_output)
            )
        )

    monkeypatch.setattr(
        comment_drafts,
        "analyze_jira_issue",
        fake_analysis
    )
    monkeypatch.setattr(
        comment_drafts,
        "chat",
        fake_chat
    )

    result = comment_drafts.draft_jira_comment("CLIMS-123")

    assert result["issue_key"] == "CLIMS-123"
    assert result["status"] == "draft"
    assert result["requires_approval"] is True
    assert result["posted_to_jira"] is False
    assert len(result["comment"]) > 20
