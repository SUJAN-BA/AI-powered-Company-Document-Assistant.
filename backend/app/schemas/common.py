from typing import Generic, TypeVar

from pydantic import BaseModel


DataT = TypeVar("DataT")


class ApiResponse(BaseModel, Generic[DataT]):
    success: bool
    message: str
    data: DataT | None = None


ERROR_RESPONSES = {
    code: {
        "model": ApiResponse[None],
        "description": "Standardized error response.",
    }
    for code in (400, 401, 403, 404, 409, 413, 415, 422, 500, 502, 503)
}

