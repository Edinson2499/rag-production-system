from fastapi import APIRouter, File, HTTPException, UploadFile
from openai import APIError
from pydantic import BaseModel, Field
from psycopg import Error as PsycopgError

from app.core.config import get_settings
from app.services.documents import ingest_document
from app.services.rag import answer_question
from app.database.chunk_repository import ChunkRepository

router = APIRouter()


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class CitationResponse(BaseModel):
    source: str
    page: int


class QuestionResponse(BaseModel):
    answer: str
    citations: list[CitationResponse]


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/database")
def database_health() -> dict[str, str]:
    try:
        ChunkRepository().ensure_schema()
    except PsycopgError as exc:
        raise HTTPException(status_code=503, detail="Base de datos no disponible.") from exc
    return {"status": "ok", "database": "connected"}


@router.post("/documents", status_code=201)
@router.post("/ingest", status_code=201)
def upload_document(file: UploadFile = File(...)) -> dict[str, str | int]:
    settings = get_settings()
    filename = file.filename or ""
    if not filename.lower().endswith((".pdf", ".txt", ".md")):
        raise HTTPException(status_code=415, detail="Solo se admiten archivos PDF, TXT y Markdown.")

    content = file.file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="El archivo supera el tamaño máximo permitido.")
    if not content:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    try:
        chunk_count = ingest_document(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (RuntimeError, APIError, PsycopgError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {"filename": filename, "chunks_indexed": chunk_count}


@router.post("/query", response_model=QuestionResponse)
def query(request: QuestionRequest) -> QuestionResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="La pregunta no puede estar vacía.")
    try:
        result = answer_question(question)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (RuntimeError, APIError, PsycopgError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return QuestionResponse(
        answer=result.answer,
        citations=[
            CitationResponse(source=citation.source, page=citation.page)
            for citation in result.citations
        ],
    )
