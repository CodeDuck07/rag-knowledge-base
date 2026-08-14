"""Оркестрация: инжест документа и ответ на вопрос."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from app.config import Settings, get_settings
from app.rag.chunking import split_into_chunks
from app.rag.embeddings import Embedder, get_embedder
from app.rag.loader import load_text
from app.rag.qa import generate_answer
from app.rag.store import (
    add_chunks,
    collection_count,
    delete_by_source,
    list_sources,
    query_similar,
)
from app.schemas import IngestResponse, SourceChunk


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", name).strip("-").lower()
    return slug or "document"


def ingest_file(
    path: Path,
    *,
    settings: Settings | None = None,
    embedder: Embedder | None = None,
) -> IngestResponse:
    settings = settings or get_settings()
    embedder = embedder or get_embedder(settings)
    text = load_text(path)
    chunks = split_into_chunks(
        text,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    )
    if not chunks:
        raise ValueError("После нарезки не получилось ни одного чанка")

    documents = [c.text for c in chunks]
    embeddings = embedder.embed_documents(documents)
    source = path.name
    digest = hashlib.sha1(f"{source}:{path}".encode("utf-8")).hexdigest()[:8]
    ids = [f"{_slug(source)}-{digest}-{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "source": source,
            "section": chunk.section,
            "index": chunk.index,
        }
        for chunk in chunks
    ]
    delete_by_source(source, settings=settings)
    total = add_chunks(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
        settings=settings,
    )
    return IngestResponse(
        document_id=digest,
        filename=source,
        chunks=len(chunks),
        collection_size=total,
    )


def ask(
    question: str,
    *,
    top_k: int | None = None,
    settings: Settings | None = None,
    embedder: Embedder | None = None,
) -> tuple[str, str, list[SourceChunk]]:
    settings = settings or get_settings()
    embedder = embedder or get_embedder(settings)
    k = top_k or settings.top_k
    query_vec = embedder.embed_query(question)
    raw = query_similar(query_vec, k, settings=settings)

    documents = (raw.get("documents") or [[]])[0]
    metadatas = (raw.get("metadatas") or [[]])[0]
    distances = (raw.get("distances") or [[]])[0]
    ids = (raw.get("ids") or [[]])[0]

    sources: list[SourceChunk] = []
    for i, text in enumerate(documents):
        meta = metadatas[i] if i < len(metadatas) else {}
        distance = distances[i] if i < len(distances) else None
        score = None if distance is None else round(1 - float(distance), 4)
        sources.append(
            SourceChunk(
                chunk_id=str(ids[i]) if i < len(ids) else str(i),
                source=str(meta.get("source", "")),
                section=str(meta.get("section", "")),
                score=score,
                text=text,
            )
        )

    answer, mode = generate_answer(question, sources, settings=settings)
    return answer, mode, sources


def ensure_sample_ingested(settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    if collection_count(settings) > 0:
        return
    sample = Path(settings.sample_doc)
    if sample.exists():
        ingest_file(sample, settings=settings)


def stats(settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    return {
        "collection": settings.collection_name,
        "chunks": collection_count(settings),
        "documents": list_sources(settings),
        "llm_configured": settings.llm_configured(),
        "embedding_model": settings.embedding_model,
    }
