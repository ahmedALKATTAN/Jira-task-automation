
from fastapi.testclient import TestClient

from app.main import app
from app.reviewer_auth import require_reviewer


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_rag_requires_authentication():
    response = client.post(
        "/docs/ask",
        json={
            "question": "Explain authorization"
        },
    )

    assert response.status_code == 401


def test_approval_requires_authentication():
    response = client.post(
        "/jira/pending-drafts",
        json={
            "issue_key": "CLIMS-3801"
        },
    )

    assert response.status_code == 401


def test_authenticated_rag(monkeypatch):
    import app.main as main

    # Fake RAG result: no actual Ollama call.
    monkeypatch.setattr(
        main,
        "ask_documentation",
        lambda question: {
            "answer": "HTTP 403 Forbidden",
            "sources": [],
        },
    )

    # Only bypass authentication inside this test.
    app.dependency_overrides[require_reviewer] = (
        lambda: True
    )

    try:
        response = client.post(
            "/docs/ask",
            json={
                "question": "Explain authorization"
            },
        )

        assert response.status_code == 200
        assert "403" in response.json()["answer"]

    finally:
        app.dependency_overrides.clear()
