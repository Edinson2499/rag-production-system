from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import get_settings

if TYPE_CHECKING:
    from langchain_postgres import PGVector

@lru_cache
def get_vector_store() -> "PGVector":
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("Configura OPENAI_API_KEY para crear embeddings y generar respuestas.")

    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector

    embeddings = OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.openai_api_key,
    )
    return PGVector(
        embeddings=embeddings,
        collection_name=settings.pgvector_collection,
        connection=settings.database_url,
        use_jsonb=True,
    )
