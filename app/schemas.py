from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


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
