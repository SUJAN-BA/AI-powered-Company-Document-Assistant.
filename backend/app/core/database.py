"""MongoDB client and collection initialization."""

from functools import lru_cache

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import CollectionInvalid

from app.core.config import get_settings


@lru_cache
def get_mongo_client() -> AsyncIOMotorClient:
    settings = get_settings()
    return AsyncIOMotorClient(settings.mongodb_url)


def get_database() -> AsyncIOMotorDatabase:
    settings = get_settings()
    return get_mongo_client()[settings.database_name]


def close_mongo_client() -> None:
    if get_mongo_client.cache_info().currsize:
        get_mongo_client().close()


def get_collection_validators() -> dict[str, dict]:
    return {
        "users": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["name", "email", "password_hash", "is_active", "created_at", "updated_at"],
                "properties": {
                    "_id": {"bsonType": "objectId"},
                    "name": {"bsonType": "string", "minLength": 1},
                    "email": {"bsonType": "string", "minLength": 3},
                    "password_hash": {"bsonType": "string"},
                    "is_active": {"bsonType": "bool"},
                    "created_at": {"bsonType": "date"},
                    "updated_at": {"bsonType": "date"},
                },
            }
        },
        "documents": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": [
                    "user_id", "original_filename", "stored_filename", "file_type",
                    "file_size", "file_path", "processing_status", "total_chunks",
                    "created_at", "updated_at",
                ],
                "properties": {
                    "_id": {"bsonType": "objectId"},
                    "user_id": {"bsonType": "objectId"},
                    "processing_status": {
                        "enum": ["uploaded", "processing", "completed", "failed"]
                    },
                    "total_chunks": {"bsonType": "int", "minimum": 0},
                    "file_size": {"bsonType": ["int", "long"], "minimum": 0},
                    "error_message": {"bsonType": ["string", "null"]},
                    "created_at": {"bsonType": "date"},
                    "updated_at": {"bsonType": "date"},
                },
            }
        },
        "conversations": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["user_id", "title", "created_at", "updated_at"],
                "properties": {
                    "_id": {"bsonType": "objectId"},
                    "user_id": {"bsonType": "objectId"},
                    "title": {"bsonType": "string", "minLength": 1, "maxLength": 200},
                    "created_at": {"bsonType": "date"},
                    "updated_at": {"bsonType": "date"},
                },
            }
        },
        "messages": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["conversation_id", "user_id", "role", "content", "created_at"],
                "properties": {
                    "_id": {"bsonType": "objectId"},
                    "conversation_id": {"bsonType": "objectId"},
                    "user_id": {"bsonType": "objectId"},
                    "role": {"enum": ["user", "assistant"]},
                    "content": {"bsonType": "string"},
                    "source_references": {"bsonType": "array"},
                    "created_at": {"bsonType": "date"},
                },
            }
        },
        "revoked_tokens": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["_id", "user_id", "expires_at"],
                "properties": {
                    "_id": {"bsonType": "string"},
                    "user_id": {"bsonType": "objectId"},
                    "expires_at": {"bsonType": "date"},
                },
            }
        },
    }


async def create_database_schema() -> None:
    """Create MongoDB collections and indexes when explicitly invoked."""
    database = get_database()

    for collection_name, validator in get_collection_validators().items():
        try:
            await database.create_collection(
                collection_name,
                validator=validator,
                validationLevel="strict",
                validationAction="error",
            )
        except CollectionInvalid:
            await database.command({
                "collMod": collection_name,
                "validator": validator,
                "validationLevel": "strict",
                "validationAction": "error",
            })

    await database.users.create_index("email", unique=True)
    await database.users.create_index("is_active")
    await database.documents.create_index([("user_id", 1), ("created_at", -1)])
    await database.documents.create_index("processing_status")
    await database.conversations.create_index([("user_id", 1), ("updated_at", -1)])
    await database.messages.create_index([("conversation_id", 1), ("created_at", 1)])
    await database.messages.create_index("user_id")
    await database.revoked_tokens.create_index("expires_at", expireAfterSeconds=0)


