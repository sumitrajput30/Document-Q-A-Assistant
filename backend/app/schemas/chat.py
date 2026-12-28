from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    document_ids: list[str] | None = None
    conversation_id: str | None = None


class SourceReference(BaseModel):
    document_id: str
    filename: str
    page: int | None = None
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceReference]
    conversation_id: str


class HistoryMessage(BaseModel):
    role: str
    content: str
    created_at: datetime
    sources: list[SourceReference] = Field(default_factory=list)


class ChatHistoryResponse(BaseModel):
    messages: list[HistoryMessage]


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummary]


class ConversationResponse(ConversationSummary):
    messages: list[HistoryMessage]

