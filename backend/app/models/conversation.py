from datetime import datetime

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class Conversation(BaseModel):
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)

    id: ObjectId = Field(alias="_id")
    user_id: ObjectId
    title: str
    created_at: datetime
    updated_at: datetime
