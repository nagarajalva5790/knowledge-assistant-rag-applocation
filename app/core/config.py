from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Knowledge Assistant"
    app_version: str = "0.1.0"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    log_level: str = Field(
        default="INFO",
        pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
    )
    upload_dir: Path = Path("storage/documents")
    extracted_text_dir: Path = Path("storage/extracted")
    chunk_dir: Path = Path("storage/chunks")
    metadata_path: Path = Path("storage/documents_metadata.json")
    chunk_size: int = Field(default=1000, gt=0)
    chunk_overlap: int = Field(default=200, ge=0)
    # Provider configuration
    embedding_provider: str = Field(default="huggingface", description="Embedding provider (e.g., huggingface)")
    llm_provider: str = Field(default="groq", description="LLM provider (e.g., groq)")

    # Groq (LLM) settings
    groq_api_key: str = Field(default="", description="Groq API key for LLM provider")
    llm_model: str = Field(
        default="llama-3.3-70b-versatile",
        description="LLM model for QA (provider-specific)",
    )

    # HuggingFace Embeddings settings
    embedding_model: str = Field(
        default="BAAI/bge-small-en-v1.5",
        description="HuggingFace / sentence-transformers model name for embeddings",
    )

    qdrant_url: str = Field(
        default="http://localhost:6333",
        description="Qdrant server URL",
    )
    qdrant_api_key: str = Field(
        default="",
        description="Qdrant API key (optional)",
    )
    collection_name: str = Field(
        default="documents",
        description="Qdrant collection name",
    )
    force_recreate_collection: bool = Field(
        default=False,
        description="If true, delete and recreate the Qdrant collection when inserting vectors (destructive)",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_chunk_settings(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

