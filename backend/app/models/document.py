from datetime import datetime
from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class Document(BaseModel):
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)

    id: ObjectId = Field(alias="_id")
    user_id: ObjectId
    original_filename: str
    stored_filename: str
    file_type: str
    file_size: int
    file_path: str
    processing_status: Literal["uploaded", "processing", "completed", "failed"]
    total_chunks: int = 0
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
