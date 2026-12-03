from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: str
    original_filename: str
    file_type: str
    file_size: int = Field(ge=0)
    processing_status: Literal["uploaded", "processing", "completed", "failed"]
    total_chunks: int = Field(ge=0)
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentStatusResponse(BaseModel):
    id: str
    processing_status: Literal["uploaded", "processing", "completed", "failed"]
    total_chunks: int = Field(ge=0)
    error_message: str | None = None
