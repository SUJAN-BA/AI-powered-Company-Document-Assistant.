from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.dependencies.auth import get_current_user
from app.schemas.chat import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationPage,
    ConversationResponse,
    MessageCreateRequest,
    MessageResponse,
)
from app.schemas.common import ApiResponse, ERROR_RESPONSES
from app.services.chat_service import (
    create_conversation as store_conversation,
    delete_conversation as remove_conversation,
    get_conversation as fetch_conversation,
    list_conversations as fetch_conversations,
    send_message as store_message,
)


router = APIRouter(prefix="/api/chat", tags=["Chat"])

ConversationId = Annotated[
    str,
    Path(
        description="MongoDB ObjectId of the conversation.",
        pattern="^[a-fA-F0-9]{24}$",
    ),
]


@router.post(
    "/conversations",
    response_model=ApiResponse[ConversationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a conversation",
    responses=ERROR_RESPONSES,
)
async def create_conversation(
    payload: ConversationCreateRequest,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    conversation = await store_conversation(database, current_user, payload.title)
    return {
        "success": True,
        "message": "Conversation created successfully.",
        "data": conversation,
    }


@router.get(
    "/conversations",
    response_model=ApiResponse[ConversationPage],
    summary="List your conversations",
    responses=ERROR_RESPONSES,
)
async def list_conversations(
    offset: Annotated[int, Query(ge=0, description="Number of conversations to skip.")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum conversations to return.")] = 20,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    conversations = await fetch_conversations(database, current_user, offset, limit)
    return {
        "success": True,
        "message": "Conversations retrieved successfully.",
        "data": conversations,
    }


@router.get(
    "/conversations/{conversation_id}",
    response_model=ApiResponse[ConversationDetailResponse],
    summary="Get a conversation and its messages",
    responses=ERROR_RESPONSES,
)
async def get_conversation(
    conversation_id: ConversationId,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    conversation = await fetch_conversation(database, current_user, conversation_id)
    return {
        "success": True,
        "message": "Conversation retrieved successfully.",
        "data": conversation,
    }


@router.delete(
    "/conversations/{conversation_id}",
    response_model=ApiResponse[None],
    summary="Delete a conversation",
    responses=ERROR_RESPONSES,
)
async def delete_conversation(
    conversation_id: ConversationId,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    await remove_conversation(database, current_user, conversation_id)
    return {
        "success": True,
        "message": "Conversation and its messages deleted successfully.",
        "data": None,
    }


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ApiResponse[MessageResponse],
    summary="Send a question to a conversation",
    responses=ERROR_RESPONSES,
)
async def send_message(
    conversation_id: ConversationId,
    payload: MessageCreateRequest,
    current_user: dict = Depends(get_current_user),
    database: AsyncIOMotorDatabase = Depends(get_database),
):
    message = await store_message(
        database,
        current_user,
        conversation_id,
        payload,
    )
    return {
        "success": True,
        "message": "Message processed successfully.",
        "data": message,
    }
