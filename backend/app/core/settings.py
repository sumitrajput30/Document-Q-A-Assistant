from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Document QA Assistant"
    app_env: str = "development"
    debug: bool = False
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:5173"
    allowed_origins: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_embedding_model: str = "models/gemini-embedding-001"
    llm_timeout_seconds: int = Field(default=120, ge=10, le=600)
    llm_max_retries: int = Field(default=2, ge=0, le=6)
    chroma_persist_directory: str = "./chroma_db"
    metadata_database_path: str = "./document_metadata.sqlite3"
    chroma_collection_name: str = "document_collection_gemini"
    chunk_size: int = Field(default=1000, ge=100, le=10000)
    chunk_overlap: int = Field(default=200, ge=0, le=2000)
    retriever_top_k: int = Field(default=4, ge=1, le=20)
    max_upload_size_mb: int = Field(default=20, ge=1, le=100)
    allowed_file_types: str = "pdf,docx,txt"

    model_config = SettingsConfigDict(
        env_file=(
            Path(__file__).resolve().parents[3] / ".env",
            Path(__file__).resolve().parents[2] / ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_extensions(self) -> set[str]:
        return {item.strip().lower().lstrip(".") for item in self.allowed_file_types.split(",") if item.strip()}

    @property
    def chroma_path(self) -> Path:
        path = Path(self.chroma_persist_directory)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[3] / path
        return path

    @property
    def metadata_database(self) -> Path:
        path = Path(self.metadata_database_path)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[3] / path
        return path

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_less_than_chunk(cls, value: int, info):
        chunk_size = info.data.get("chunk_size", 1000)
        if value >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()

