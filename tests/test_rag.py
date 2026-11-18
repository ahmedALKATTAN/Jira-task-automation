
from app.rag import split_text


def test_short_document():
    chunks = split_text("Hello RAG")

    assert chunks == ["Hello RAG"]


def test_long_document_is_split():
    document = "A" * 1200

    chunks = split_text(document)

    assert len(chunks) > 1
    assert all(len(chunk) <= 500 for chunk in chunks)


def test_chunks_have_overlap():
    document = "A" * 400 + "B" * 400

    chunks = split_text(
        document,
        size=500,
        overlap=100,
    )

    assert chunks[0][-100:] == chunks[1][:100]
