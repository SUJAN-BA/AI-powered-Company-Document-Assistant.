from datetime import datetime
from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class SourceReference(BaseModel):
    document_id: str
    filename: str
    page_number: int | None = None
    chunk_index: int


class Message(BaseModel):
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)

    id: ObjectId = Field(alias="_id")
    conversation_id: ObjectId
    user_id: ObjectId
    role: Literal["user", "assistant"]
    content: str
    source_references: list[SourceReference] = Field(default_factory=list)
    created_at: datetime
