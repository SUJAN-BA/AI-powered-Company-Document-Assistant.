import asyncio
from functools import lru_cache

from app.core.config import get_settings


@lru_cache(maxsize=1)
def _get_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def _encode_texts(texts: list[str]) -> tuple[list[list[float]], int]:
    model = _get_model(get_settings().embedding_model_name)
    vectors = model.encode(texts, normalize_embeddings=True)
    dimension = int(vectors.shape[1])
    configured_dimension = get_settings().embedding_vector_dimension
    if configured_dimension is not None and configured_dimension != dimension:
        raise RuntimeError(
            "Configured embedding dimension does not match the selected model."
        )
    return vectors.tolist(), dimension


async def encode_texts(texts: list[str]) -> tuple[list[list[float]], int]:
    if not texts:
        raise ValueError("At least one text is required to generate embeddings.")
    return await asyncio.to_thread(_encode_texts, texts)
