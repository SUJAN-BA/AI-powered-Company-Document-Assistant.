"""Qdrant collection configuration."""

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import PayloadSchemaType, VectorParams

from app.core.config import get_settings


def get_qdrant_client() -> AsyncQdrantClient:
    settings = get_settings()
    return AsyncQdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
    )


async def create_vector_collection(vector_dimension: int | None = None) -> None:
    settings = get_settings()
    dimension = vector_dimension or settings.embedding_vector_dimension
    if dimension is None:
        raise RuntimeError(
            "EMBEDDING_VECTOR_DIMENSION must match the selected embedding model."
        )

    client = get_qdrant_client()
    try:
        exists = await client.collection_exists(settings.qdrant_collection_name)
        if exists:
            collection = await client.get_collection(settings.qdrant_collection_name)
            configured_dimension = collection.config.params.vectors.size
            if configured_dimension != dimension:
                raise RuntimeError(
                    "Configured embedding model dimension does not match the Qdrant collection."
                )
        else:
            await client.create_collection(
                collection_name=settings.qdrant_collection_name,
                vectors_config=VectorParams(
                    size=dimension,
                    distance="Cosine",
                ),
            )

        await client.create_payload_index(
            collection_name=settings.qdrant_collection_name,
            field_name="user_id",
            field_schema=PayloadSchemaType.KEYWORD,
        )
        await client.create_payload_index(
            collection_name=settings.qdrant_collection_name,
            field_name="document_id",
            field_schema=PayloadSchemaType.KEYWORD,
        )
        await client.create_payload_index(
            collection_name=settings.qdrant_collection_name,
            field_name="filename",
            field_schema=PayloadSchemaType.KEYWORD,
        )
    finally:
        await client.close()
