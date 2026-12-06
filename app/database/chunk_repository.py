from urllib.parse import urlsplit, urlunsplit

import psycopg
from langchain_core.documents import Document
from psycopg.types.json import Jsonb

from app.core.config import get_settings


def _psycopg_url() -> str:
    url = get_settings().database_url
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


class ChunkRepository:
    def _connect(self) -> psycopg.Connection:
        return psycopg.connect(_psycopg_url())

    def ensure_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS rag_chunks (
                    id TEXT PRIMARY KEY,
                    page_content TEXT NOT NULL,
                    metadata JSONB NOT NULL
                )
                """
            )

    def ids_for_source(self, source: str) -> list[str]:
        self.ensure_schema()
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id FROM rag_chunks WHERE metadata->>'source' = %s",
                (source,),
            ).fetchall()
        return [row[0] for row in rows]

    def replace_source(self, source: str, documents: list[Document]) -> None:
        self.ensure_schema()
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM rag_chunks WHERE metadata->>'source' = %s",
                (source,),
            )
            connection.executemany(
                """
                INSERT INTO rag_chunks (id, page_content, metadata)
                VALUES (%s, %s, %s)
                """,
                [
                    (document.id, document.page_content, Jsonb(document.metadata))
                    for document in documents
                ],
            )

    def get_all(self) -> list[Document]:
        self.ensure_schema()
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, page_content, metadata FROM rag_chunks"
            ).fetchall()
        return [
            Document(id=row[0], page_content=row[1], metadata=row[2])
            for row in rows
        ]
