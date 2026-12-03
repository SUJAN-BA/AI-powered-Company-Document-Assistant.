from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from bson import ObjectId


class User(BaseModel):
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)

    id: ObjectId = Field(alias="_id")
    name: str
    email: EmailStr
    password_hash: str
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
