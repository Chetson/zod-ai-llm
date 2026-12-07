from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.paths import PROJECT_ROOT


class Settings(BaseSettings):
    """Настройки приложения из переменных окружения и `.env`."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # PostgreSQL / pgvector
    database_url: str = (
        "postgresql+asyncpg://zodkb:zodkb@localhost:5432/zodkb"
    )

    # Данные
    knowledge_dir: Path = PROJECT_ROOT / "knowledge"
    chunks_path: Path = PROJECT_ROOT / "build" / "chunks.jsonl"
    chunk_max_chars: int = 1500
    chunk_overlap: int = 150
    auto_refresh_chunks: bool = True

    # Эмбеддинги (OpenCode Go, OpenAI-compatible API)
    opencode_api_key: str | None = None
    embedding_api_key: str | None = None
    embedding_base_url: str = (
        "https://opencode.ai/inference/go/openai/v1"
    )
    embedding_model: str = "qwen3-embedding-8b"
    embedding_dimensions: int = 1024
    embedding_batch_size: int = 32
    embedding_send_dimensions: bool = True
    embedding_query_prefix: str = ""
    embedding_timeout_seconds: float = 120.0
    embedding_max_retries: int = 5

    # HTTP API
    api_auth_token: str | None = None
    cors_origins: str = "*"

    @property
    def resolved_embedding_api_key(self) -> str | None:
        key = self.embedding_api_key or self.opencode_api_key
        return key.strip() if key and key.strip() else None

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
