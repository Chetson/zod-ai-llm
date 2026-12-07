from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    limit: int = Field(default=10, ge=1, le=50)
    category: str | None = None
    source: str | None = None
    min_similarity: float | None = Field(default=None, ge=0.0, le=1.0)


class SearchResult(BaseModel):
    id: str
    document_path: str
    title: str
    section: str
    category: str
    source: str
    ordinal: int
    content: str
    distance: float
    similarity: float


class SearchResponse(BaseModel):
    query: str
    model: str
    count: int
    results: list[SearchResult]


class ChunkDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_path: str
    title: str
    section: str
    category: str
    source: str
    ordinal: int
    content: str
    content_hash: str
    embedding_model: str
    updated_at: datetime


class DocumentSummaryModel(BaseModel):
    document_path: str
    title: str
    category: str
    source: str
    chunks: int
    updated_at: datetime | None


class StatsResponse(BaseModel):
    total_chunks: int
    total_documents: int
    by_category: dict[str, int]
    embedding_models: list[str]
    embedding_dimensions: int
    last_updated: datetime | None


class HealthResponse(BaseModel):
    status: str
    chunks: int
    embedding_model: str
    indexed_model: str | None
    model_matches: bool
    redis: str = "ok"


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=20000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list, max_length=40)
    message: str | None = Field(default=None, min_length=1, max_length=20000)
    session_id: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def validate_payload(self) -> ChatRequest:
        if not self.message and not self.messages:
            raise ValueError("Нужно передать message или messages")
        return self


class ChatSource(BaseModel):
    id: str
    title: str
    section: str
    category: str
    source: str
    document_path: str
    similarity: float | None = None


class ChatUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


class EvalResult(BaseModel):
    checked: bool
    passed: bool | None = None
    grounded: bool | None = None
    confidence: float | None = None
    unsupported_claims: list[str] = Field(default_factory=list)
    reason: str | None = None
    model: str | None = None
    error: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    research: str
    sources: list[ChatSource]
    lead_model: str
    formatter_model: str
    elapsed_ms: int
    used_tool: bool
    usage: ChatUsage
    evaluation: EvalResult | None = None


class SessionMessage(BaseModel):
    role: str
    content: str
    created_at: str
    sources: list[ChatSource] = Field(default_factory=list)
    evaluation: EvalResult | None = None
    used_tool: bool = False


class ChatSessionResponse(BaseModel):
    session_id: str
    title: str
    summary: str
    created_at: str
    updated_at: str
    messages: list[SessionMessage]


class ChatConfigResponse(BaseModel):
    lead_model: str
    formatter_model: str
    eval_model: str
    eval_enabled: bool
    configured: bool
    chunks: int
    memory_backend: str
    session_ttl_seconds: int
