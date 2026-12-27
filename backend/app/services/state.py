from dataclasses import dataclass, field
from datetime import datetime, timezone
import sqlite3

from app.core.settings import get_settings


@dataclass
class StoredDocument:
    id: str
    filename: str
    file_type: str
    size_bytes: int
    chunks: int
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class HistoryItem:
    role: str
    content: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


history: list[HistoryItem] = []


class DocumentRepository:
    """Small persistent metadata store for the single-instance Chroma deployment."""

    def __init__(self):
        self.path = get_settings().metadata_database
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    chunks INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _document(row: sqlite3.Row) -> StoredDocument:
        return StoredDocument(
            id=row["id"], filename=row["filename"], file_type=row["file_type"],
            size_bytes=row["size_bytes"], chunks=row["chunks"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def list(self) -> list[StoredDocument]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
        return [self._document(row) for row in rows]

    def get(self, document_id: str) -> StoredDocument | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
        return self._document(row) if row else None

    def add(self, document: StoredDocument) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO documents (id, filename, file_type, size_bytes, chunks, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (document.id, document.filename, document.file_type, document.size_bytes,
                 document.chunks, document.created_at.isoformat()),
            )

    def delete(self, document_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))


documents = DocumentRepository()

