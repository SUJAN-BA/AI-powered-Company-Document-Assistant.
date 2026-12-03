from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "company_document_assistant"
    jwt_secret_key: str = Field(default="change-me-before-production")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    gemini_api_key: str | None = None
    upload_directory: str = "uploads"
    max_upload_size_mb: int = 20
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_vector_dimension: int | None = None
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()

