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

    # LLM-слой (OpenCode Go / Ollama)
    llm_provider: str = "openai"
    llm_base_url: str = "https://opencode.ai/inference/go/openai/v1"
    llm_ollama_base_url: str = "http://host.docker.internal:11434"
    llm_num_ctx: int = 16384
    llm_keep_alive: str = "30m"
    llm_api_key: str | None = None
    llm_lead_model: str = "hy4-flash"
    llm_formatter_model: str = "glm-5.3-flash"
    llm_lead_reasoning_effort: str | None = "high"
    llm_formatter_reasoning_effort: str | None = None
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = 4096
    llm_agent_max_steps: int = 3
    llm_history_messages: int = 8
    llm_request_timeout_seconds: float = 120.0

    # Redis: сессии и память диалогов
    redis_url: str = "redis://localhost:6380/0"
    session_ttl_seconds: int = 7 * 24 * 3600
    session_max_messages: int = 200
    session_summary_trigger: int = 12
    session_keep_recent: int = 8
    llm_summary_model: str = "hy4-flash"
    llm_summary_reasoning_effort: str | None = "none"
    llm_summary_max_output_tokens: int = 600
    llm_query_model: str = "qwen3:1.7b"
    llm_query_reasoning_effort: str | None = "none"
    llm_query_max_output_tokens: int = 512

    # Eval-слой: проверка RAG-ответов на выдумки
    eval_enabled: bool = True
    eval_model: str = "gpt-6-luna"
    eval_temperature: float = 0.0
    eval_max_output_tokens: int = 1024
    eval_min_confidence: float = 0.65
    eval_max_sources: int = 6
    eval_source_chars: int = 1800
    eval_reasoning_effort: str | None = "low"

    @property
    def resolved_llm_api_key(self) -> str | None:
        key = self.llm_api_key or self.opencode_api_key
        return key.strip() if key and key.strip() else None

    @property
    def resolved_embedding_api_key(self) -> str | None:
        key = self.embedding_api_key or self.opencode_api_key
        if key and key.strip():
            return key.strip()
        base = self.embedding_base_url.lower()
        if "11434" in base or "localhost" in base or "127.0.0.1" in base:
            return "ollama"
        return None

    @property
    def llm_ready(self) -> bool:
        if self.llm_provider.strip().lower() == "ollama":
            return True
        return bool(self.resolved_llm_api_key)

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
