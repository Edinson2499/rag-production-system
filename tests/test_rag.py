from langchain_core.documents import Document

from app.services.rag import (
    NO_DOCUMENTED_INFORMATION,
    _lexical_coverage,
    _rank_bm25,
)
from app.utils.chunking import split_documents


def test_chunking_preserves_source_and_page_metadata() -> None:
    chunks = split_documents(
        [
            Document(
                page_content="A " * 120,
                metadata={"source": "manual.pdf", "page": 4},
            )
        ],
        chunk_size=100,
        chunk_overlap=20,
    )

    assert len(chunks) > 1
    assert all(chunk.metadata["source"] == "manual.pdf" for chunk in chunks)
    assert all(chunk.metadata["page"] == 4 for chunk in chunks)


def test_bm25_finds_exact_error_code_and_lexical_coverage() -> None:
    documents = [
        Document(
            id="network",
            page_content="Reinicie el router para resolver problemas de red.",
            metadata={"source": "network.md", "page": 1},
        ),
        Document(
            id="error",
            page_content="El código de error 404 indica que el servicio no está disponible.",
            metadata={"source": "errors.pdf", "page": 9},
        ),
    ]

    results = _rank_bm25("What does the error 404 mean?", documents, k=2)

    assert results[0].metadata["source"] == "errors.pdf"
    assert _lexical_coverage("What does the error 404 mean?", results) >= 0.5


def test_missing_evidence_returns_level_two_fallback(monkeypatch) -> None:
    from types import SimpleNamespace

    import app.services.rag as rag

    monkeypatch.setattr(
        rag,
        "get_settings",
        lambda: SimpleNamespace(openai_api_key="test-key", retrieval_k=5),
    )
    monkeypatch.setattr(rag, "_hybrid_search", lambda question, k: ([], 0.0, 0.0))

    result = rag.answer_question("¿Cómo resuelvo este incidente?")

    assert result.answer == NO_DOCUMENTED_INFORMATION
    assert result.citations == []


def test_api_exposes_ingest_alias_and_database_health() -> None:
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    assert "/api/v1/ingest" in app.openapi()["paths"]
    assert client.get("/api/v1/health").status_code == 200
