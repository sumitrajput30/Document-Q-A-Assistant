from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_type: str
    size_bytes: int
    chunks: int
    created_at: datetime


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]

