from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        return (dotenv_settings,)

    mongodb_url: str = Field(min_length=1)
    database_name: str = Field(min_length=1)
    jwt_secret_key: str = Field(min_length=1)
    jwt_algorithm: str = Field(min_length=1)
    access_token_expire_minutes: int = Field(gt=0)
    qdrant_url: str = Field(min_length=1)
    qdrant_api_key: str = Field(min_length=1)
    qdrant_collection_name: str = Field(min_length=1)
    gemini_api_key: str = Field(min_length=1)
    gemini_api_base_url: str = Field(min_length=1)
    gemini_model_name: str = Field(min_length=1)
    gemini_timeout_seconds: float = Field(gt=0)
    upload_directory: str = Field(min_length=1)
    max_upload_size_mb: int = Field(gt=0)
    embedding_model_name: str = Field(min_length=1)
    embedding_vector_dimension: int = Field(gt=0)
    chunk_size: int = Field(gt=0)
    chunk_overlap: int = Field(ge=0)
    rag_top_k: int = Field(gt=0)
    rag_score_threshold: float = Field(ge=0, le=1)
    cors_origins: list[str]


@lru_cache
def get_settings() -> Settings:
    return Settings()

