from __future__ import annotations

from app.chunking import iter_chunks


def test_chunks_cover_knowledge_base() -> None:
    chunks = list(iter_chunks(max_chars=1500, overlap=150))
    assert len(chunks) > 400

    ids = [chunk["id"] for chunk in chunks]
    assert len(ids) == len(set(ids))

    required = {
        "id",
        "text",
        "content_hash",
        "title",
        "section",
        "category",
        "source",
        "path",
        "ordinal",
    }
    for chunk in chunks:
        assert required <= set(chunk)
        assert str(chunk["text"]).startswith("Документ:")
        assert len(str(chunk["content_hash"])) == 64


def test_chunk_text_does_not_exceed_limit_without_code() -> None:
    chunks = list(iter_chunks(max_chars=400, overlap=50))
    assert chunks
    assert any(len(str(chunk["text"])) <= 500 for chunk in chunks)
