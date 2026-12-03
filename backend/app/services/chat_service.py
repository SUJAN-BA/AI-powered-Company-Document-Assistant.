from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException, status

from app.schemas.chat import (
    ConversationDetailResponse,
    ConversationPage,
    ConversationResponse,
    MessageCreateRequest,
    MessageResponse,
)
from app.services.rag_service import answer_question, validate_document_access


def _object_id(value: str, resource_name: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"{resource_name} ID must be a 24-character hexadecimal ObjectId.",
        )
    return ObjectId(value)


def _conversation_response(conversation: dict) -> ConversationResponse:
    return ConversationResponse(
        id=str(conversation["_id"]),
        title=conversation["title"],
        created_at=conversation["created_at"],
        updated_at=conversation["updated_at"],
    )


def _message_response(message: dict) -> MessageResponse:
    return MessageResponse(
        id=str(message["_id"]),
        role=message["role"],
        content=message["content"],
        source_references=message.get("source_references", []),
        created_at=message["created_at"],
    )


async def _owned_conversation(database, user: dict, conversation_id: str) -> dict:
    conversation = await database.conversations.find_one(
        {
            "_id": _object_id(conversation_id, "Conversation"),
            "user_id": ObjectId(user["id"]),
        }
    )
    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    return conversation


async def create_conversation(database, user: dict, title: str) -> ConversationResponse:
    now = datetime.now(timezone.utc)
    conversation = {
        "user_id": ObjectId(user["id"]),
        "title": title.strip(),
        "created_at": now,
        "updated_at": now,
    }
    result = await database.conversations.insert_one(conversation)
    conversation["_id"] = result.inserted_id
    return _conversation_response(conversation)


async def list_conversations(
    database,
    user: dict,
    offset: int,
    limit: int,
) -> ConversationPage:
    owner = ObjectId(user["id"])
    collection = database.conversations
    total = await collection.count_documents({"user_id": owner})
    cursor = (
        collection.find({"user_id": owner})
        .sort("updated_at", -1)
        .skip(offset)
        .limit(limit)
    )
    items = await cursor.to_list(length=limit)
    return ConversationPage(
        items=[_conversation_response(item) for item in items],
        total=total,
        offset=offset,
        limit=limit,
    )


async def get_conversation(
    database,
    user: dict,
    conversation_id: str,
) -> ConversationDetailResponse:
    conversation = await _owned_conversation(database, user, conversation_id)
    cursor = (
        database.messages.find(
            {
                "conversation_id": conversation["_id"],
                "user_id": ObjectId(user["id"]),
            }
        )
        .sort("created_at", 1)
    )
    messages = await cursor.to_list(length=None)
    response = _conversation_response(conversation)
    return ConversationDetailResponse(
        **response.model_dump(),
        messages=[_message_response(message) for message in messages],
    )


async def delete_conversation(database, user: dict, conversation_id: str) -> None:
    conversation = await _owned_conversation(database, user, conversation_id)
    owner = ObjectId(user["id"])
    await database.messages.delete_many(
        {"conversation_id": conversation["_id"], "user_id": owner}
    )
    await database.conversations.delete_one(
        {"_id": conversation["_id"], "user_id": owner}
    )


async def send_message(
    database,
    user: dict,
    conversation_id: str,
    payload: MessageCreateRequest,
) -> MessageResponse:
    conversation = await _owned_conversation(database, user, conversation_id)
    await validate_document_access(database, user, payload.document_ids)

    owner = ObjectId(user["id"])
    now = datetime.now(timezone.utc)
    user_message = {
        "conversation_id": conversation["_id"],
        "user_id": owner,
        "role": "user",
        "content": payload.content,
        "source_references": [],
        "created_at": now,
    }
    await database.messages.insert_one(user_message)
    await database.conversations.update_one(
        {"_id": conversation["_id"], "user_id": owner},
        {"$set": {"updated_at": now}},
    )

    answer, source_references = await answer_question(
        database,
        user,
        payload.content,
        payload.document_ids,
    )
    assistant_message = {
        "conversation_id": conversation["_id"],
        "user_id": owner,
        "role": "assistant",
        "content": answer,
        "source_references": [
            reference.model_dump() for reference in source_references
        ],
        "created_at": datetime.now(timezone.utc),
    }
    result = await database.messages.insert_one(assistant_message)
    assistant_message["_id"] = result.inserted_id
    await database.conversations.update_one(
        {"_id": conversation["_id"], "user_id": owner},
        {"$set": {"updated_at": assistant_message["created_at"]}},
    )
    return _message_response(assistant_message)
