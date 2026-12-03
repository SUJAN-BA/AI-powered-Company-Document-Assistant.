from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

class SourceReference(BaseModel):
    document_id: str
    filename: str
    page_number: int | None = None
    chunk_index: int


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Title must not be blank")
        return normalized


class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(ConversationResponse):
    messages: list["MessageResponse"] = Field(default_factory=list)


class ConversationPage(BaseModel):
    items: list[ConversationResponse]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)


class MessageCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)
    document_ids: list[str] | None = Field(default=None, min_length=1, max_length=100)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Message must not be blank")
        return normalized

    @field_validator("document_ids")
    @classmethod
    def document_ids_must_be_object_ids(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        from bson import ObjectId

        if any(not ObjectId.is_valid(value) for value in values):
            raise ValueError("Each document ID must be a 24-character hexadecimal ObjectId")
        return values


class MessageResponse(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    source_references: list[SourceReference] = Field(default_factory=list)
    created_at: datetime
