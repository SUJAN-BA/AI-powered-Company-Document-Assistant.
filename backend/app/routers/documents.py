from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from app.dependencies.auth import get_current_user
from app.schemas.document import DocumentResponse, DocumentStatusResponse


router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def upload_document(
    file: UploadFile,
    current_user: dict = Depends(get_current_user),
):
    return {"detail": "Document upload is scheduled for Day 5"}


@router.get("/", response_model=list[DocumentResponse])
async def list_documents(current_user: dict = Depends(get_current_user)):
    raise HTTPException(status_code=501, detail="Document listing is scheduled for Day 5")


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, current_user: dict = Depends(get_current_user)):
    raise HTTPException(status_code=501, detail="Document lookup is scheduled for Day 5")


@router.delete("/{document_id}", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def delete_document(document_id: str, current_user: dict = Depends(get_current_user)):
    return {"detail": "Document deletion is scheduled for Day 5"}


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(document_id: str, current_user: dict = Depends(get_current_user)):
    raise HTTPException(status_code=501, detail="Status lookup is scheduled for Day 5")
