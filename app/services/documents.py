import hashlib
from io import BytesIO
from pathlib import Path

from langchain_core.documents import Document
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.config import get_settings
from app.database.chunk_repository import ChunkRepository
from app.database.vector_store import get_vector_store
from app.utils.chunking import split_documents


def _load_pages(filename: str, content: bytes) -> list[Document]:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        try:
            reader = PdfReader(BytesIO(content))
            pages = []
            for page_number, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(
                        Document(
                            page_content=text,
                            metadata={"source": filename, "page": page_number},
                        )
                    )
            return pages
        except PdfReadError as exc:
            raise ValueError("El archivo PDF no se pudo leer.") from exc

    if suffix in {".txt", ".md"}:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Los archivos TXT y Markdown deben estar codificados en UTF-8.") from exc
        if not text.strip():
            return []
        return [Document(page_content=text, metadata={"source": filename, "page": 1})]

    raise ValueError("Solo se admiten archivos PDF, TXT y Markdown.")


def ingest_document(filename: str, content: bytes) -> int:
    pages = _load_pages(filename, content)
    settings = get_settings()
    documents = split_documents(pages, settings.chunk_size, settings.chunk_overlap)
    if not documents:
        raise ValueError("No se encontró texto extraíble en el documento.")

    for document in documents:
        identity = "\0".join(
            (
                str(document.metadata["source"]),
                str(document.metadata["page"]),
                str(document.metadata.get("start_index", 0)),
                document.page_content,
            )
        )
        document.id = hashlib.sha256(identity.encode("utf-8")).hexdigest()

    repository = ChunkRepository()
    vector_store = get_vector_store()
    previous_ids = repository.ids_for_source(filename)
    if previous_ids:
        vector_store.delete(ids=previous_ids)
    vector_store.add_documents(documents, ids=[document.id for document in documents])
    repository.replace_source(filename, documents)
    return len(documents)
