
import app.rag as rag


class FakeCollection:
    def count(self):
        return 2

    def query(self, **kwargs):
        return {
            "documents": [[
                "The backend returns HTTP 403 Forbidden."
            ]],
            "metadatas": [[
                {
                    "source": "authorization.md",
                    "chunk": 0,
                }
            ]],
        }


class FakeClient:
    def get_collection(self, *args, **kwargs):
        return FakeCollection()


def test_retrieval_returns_correct_source(monkeypatch):
    monkeypatch.setattr(
        rag,
        "get_client",
        lambda: FakeClient(),
    )

    monkeypatch.setattr(
        rag.ollama,
        "embed",
        lambda **kwargs: {
            "embeddings": [[0.1, 0.2, 0.3]]
        },
    )

    results = rag.retrieve_documents(
        "What happens without permission?"
    )

    assert len(results) == 1
    assert results[0]["source"] == "authorization.md"
    assert "403" in results[0]["text"]


def test_no_documents_found(monkeypatch):
    monkeypatch.setattr(
        rag,
        "retrieve_documents",
        lambda question: [],
    )

    result = rag.ask_documentation(
        "Explain the authorization system"
    )

    assert result["sources"] == []
    assert "No indexed documentation" in result["answer"]
