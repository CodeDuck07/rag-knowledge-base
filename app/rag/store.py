"""Постоянное векторное хранилище на ChromaDB."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb

from app.config import Settings, get_settings


def get_collection(settings: Settings | None = None):
    settings = settings or get_settings()
    Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=settings.chroma_path)
    return client.get_or_create_collection(
        name=settings.collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def delete_by_source(source: str, settings: Settings | None = None) -> None:
    collection = get_collection(settings)
    existing = collection.get(where={"source": source})
    ids = existing.get("ids") or []
    if ids:
        collection.delete(ids=ids)


def add_chunks(
    *,
    ids: list[str],
    documents: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict[str, Any]],
    settings: Settings | None = None,
) -> int:
    collection = get_collection(settings)
    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return collection.count()


def query_similar(
    query_embedding: list[float],
    top_k: int,
    settings: Settings | None = None,
) -> dict[str, Any]:
    collection = get_collection(settings)
    if collection.count() == 0:
        return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}
    return collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )


def list_sources(settings: Settings | None = None) -> list[str]:
    collection = get_collection(settings)
    if collection.count() == 0:
        return []
    data = collection.get(include=["metadatas"])
    sources = {
        str(meta.get("source", "")) for meta in (data.get("metadatas") or []) if meta
    }
    return sorted(s for s in sources if s)


def collection_count(settings: Settings | None = None) -> int:
    return get_collection(settings).count()
