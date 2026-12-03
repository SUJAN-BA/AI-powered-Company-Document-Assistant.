from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies.auth import get_current_user
from app.schemas.chat import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    MessageCreateRequest,
    MessageResponse,
)


router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def create_conversation(
    payload: ConversationCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    return {"detail": "Conversation creation is scheduled for Day 5"}


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(current_user: dict = Depends(get_current_user)):
    raise HTTPException(status_code=501, detail="Conversation listing is scheduled for Day 5")


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    raise HTTPException(status_code=501, detail="Conversation lookup is scheduled for Day 5")


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_501_NOT_IMPLEMENTED)
async def delete_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    return {"detail": "Conversation deletion is scheduled for Day 5"}


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
async def send_message(
    conversation_id: str,
    payload: MessageCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    return {"detail": "Message handling is scheduled for Day 5"}
