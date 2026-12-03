from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.document import DocumentResponse


class SourceReference(BaseModel):
    document_id: str
    filename: str
    page_number: int | None = None
    chunk_index: int


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)


class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(ConversationResponse):
    messages: list["MessageResponse"] = Field(default_factory=list)


class MessageCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)
    document_ids: list[str] | None = None


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    source_references: list[SourceReference] = Field(default_factory=list)
    created_at: datetime
