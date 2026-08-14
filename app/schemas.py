"""Pydantic-схемы API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SourceChunk(BaseModel):
    chunk_id: str
    source: str
    section: str = ""
    score: float | None = None
    text: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=10)


class AskResponse(BaseModel):
    question: str
    answer: str
    mode: str
    sources: list[SourceChunk]


class IngestResponse(BaseModel):
    document_id: str
    filename: str
    chunks: int
    collection_size: int


class StatsResponse(BaseModel):
    collection: str
    chunks: int
    documents: list[str]
    llm_configured: bool
    embedding_model: str
