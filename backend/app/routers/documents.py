from typing import Annotated

from fastapi import APIRouter, Depends, File, Path, Query, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.dependencies.auth import get_current_user
from app.schemas.common import ApiResponse, ERROR_RESPONSES
from app.schemas.document import (
    DocumentPage,
    DocumentResponse,
    DocumentStatusResponse,
)
from app.services.document_service import (
    delete_document as remove_document,
    get_document as fetch_document,
    get_document_status as fetch_document_status,
    list_documents as fetch_documents,
    upload_document as store_document,
)


router = APIRouter(prefix="/api/documents", tags=["Documents"])

DocumentId = Annotated[
    str,
    Path(
        description="MongoDB ObjectId of the document.",
        pattern="^[a-fA-F0-9]{24}$",
    ),
]


@router.post(
    "/upload",
    response_model=ApiResponse[DocumentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload and process a document",
    description="Upload a supported document as multipart/form-data. Processing completes before the response.",
    responses=ERROR_RESPONSES,
)
async def upload_document(
    file: Annotated[UploadFile, File(description="Document file to upload.")],
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    document = await store_document(database, current_user, file)
    return {
        "success": True,
        "message": "Document uploaded and processed successfully.",
        "data": document,
    }


@router.get(
    "/",
    response_model=ApiResponse[DocumentPage],
    summary="List your documents",
    responses=ERROR_RESPONSES,
)
async def list_documents(
    offset: Annotated[int, Query(ge=0, description="Number of documents to skip.")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum documents to return.")] = 20,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    documents = await fetch_documents(database, current_user, offset, limit)
    return {
        "success": True,
        "message": "Documents retrieved successfully.",
        "data": documents,
    }


@router.get(
    "/{document_id}",
    response_model=ApiResponse[DocumentResponse],
    summary="Get an owned document",
    responses=ERROR_RESPONSES,
)
async def get_document(
    document_id: DocumentId,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    document = await fetch_document(database, current_user, document_id)
    return {
        "success": True,
        "message": "Document retrieved successfully.",
        "data": document,
    }


@router.delete(
    "/{document_id}",
    response_model=ApiResponse[None],
    summary="Delete an owned document",
    responses=ERROR_RESPONSES,
)
async def delete_document(
    document_id: DocumentId,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    await remove_document(database, current_user, document_id)
    return {
        "success": True,
        "message": "Document deleted successfully.",
        "data": None,
    }


@router.get(
    "/{document_id}/status",
    response_model=ApiResponse[DocumentStatusResponse],
    summary="Get document processing status",
    responses=ERROR_RESPONSES,
)
async def get_document_status(
    document_id: DocumentId,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    document = await fetch_document_status(database, current_user, document_id)
    return {
        "success": True,
        "message": "Document status retrieved successfully.",
        "data": document,
    }
