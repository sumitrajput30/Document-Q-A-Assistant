from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import sqlite3
from typing import Dict, List, Optional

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
class StoredMessage:
    role: str
    content: str
    sources: List[Dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class StoredConversation:
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: List[StoredMessage] = field(default_factory=list)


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

    def list(self) -> List[StoredDocument]:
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


class ConversationRepository:
    """Stores chat conversations and messages alongside document metadata."""

    def __init__(self):
        self.path = get_settings().metadata_database
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    sources_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversation_messages
                ON conversation_messages (conversation_id, id)
            """)

    def _connect(self):
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _message(row: sqlite3.Row) -> StoredMessage:
        return StoredMessage(
            role=row["role"], content=row["content"],
            sources=json.loads(row["sources_json"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _summary(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"], "title": row["title"],
            "created_at": datetime.fromisoformat(row["created_at"]),
            "updated_at": datetime.fromisoformat(row["updated_at"]),
        }

    def list(self) -> List[Dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        return [self._summary(row) for row in rows]

    def get(self, conversation_id: str) -> Optional[StoredConversation]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if row is None:
                return None
            message_rows = connection.execute(
                "SELECT role, content, sources_json, created_at FROM conversation_messages "
                "WHERE conversation_id = ? ORDER BY id",
                (conversation_id,),
            ).fetchall()
        return StoredConversation(
            **self._summary(row), messages=[self._message(item) for item in message_rows]
        )

    def create(self, title: str, conversation_id: str) -> str:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (conversation_id, title, now, now),
            )
        return conversation_id

    def append_exchange(self, conversation_id: str, question: str, answer: str, sources: List[Dict]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.executemany(
                "INSERT INTO conversation_messages "
                "(conversation_id, role, content, sources_json, created_at) VALUES (?, ?, ?, ?, ?)",
                [
                    (conversation_id, "user", question, "[]", now),
                    (conversation_id, "assistant", answer, json.dumps(sources), now),
                ],
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id)
            )

    def delete(self, conversation_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))

    def all_messages(self) -> List[StoredMessage]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT role, content, sources_json, created_at FROM conversation_messages ORDER BY id"
            ).fetchall()
        return [self._message(row) for row in rows]


conversations = ConversationRepository()

