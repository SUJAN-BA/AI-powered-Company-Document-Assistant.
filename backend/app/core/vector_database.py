"""Qdrant collection configuration."""

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import PayloadSchemaType, VectorParams

from app.core.config import get_settings


COLLECTION_NAME = "company_documents"


def get_qdrant_client() -> AsyncQdrantClient:
    settings = get_settings()
    return AsyncQdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None,
    )


async def create_vector_collection() -> None:
    settings = get_settings()
    if settings.embedding_vector_dimension is None:
        raise RuntimeError(
            "EMBEDDING_VECTOR_DIMENSION must match the selected embedding model."
        )

    client = get_qdrant_client()
    try:
        exists = await client.collection_exists(COLLECTION_NAME)
        if not exists:
            await client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=settings.embedding_vector_dimension,
                    distance="Cosine",
                ),
            )

        await client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="user_id",
            field_schema=PayloadSchemaType.KEYWORD,
        )
        await client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="document_id",
            field_schema=PayloadSchemaType.KEYWORD,
        )
        await client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="filename",
            field_schema=PayloadSchemaType.KEYWORD,
        )
    finally:
        await client.close()
