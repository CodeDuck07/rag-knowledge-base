"""FastAPI-сервис RAG по базе знаний."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.rag.loader import SUPPORTED_SUFFIXES
from app.rag.service import ask, ensure_sample_ingested, ingest_file, stats
from app.schemas import AskRequest, AskResponse, IngestResponse, StatsResponse

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Path(settings.uploads_dir).mkdir(parents=True, exist_ok=True)
    ensure_sample_ingested(settings)
    yield


app = FastAPI(
    title="RAG Knowledge Base",
    description="Мини-сервис: документ → эмбеддинги → ChromaDB → ответ с цитатами.",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/stats", response_model=StatsResponse)
def get_stats() -> StatsResponse:
    return StatsResponse(**stats())


@app.post("/documents", response_model=IngestResponse)
async def upload_document(file: UploadFile = File(...)) -> IngestResponse:
    filename = Path(file.filename or "document.txt").name
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Поддерживаются только {', '.join(sorted(SUPPORTED_SUFFIXES))}",
        )
    settings = get_settings()
    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=400, detail="Пустой файл")
    if len(payload) > settings.max_upload_bytes():
        raise HTTPException(
            status_code=413,
            detail=f"Файл больше {settings.max_upload_mb} МБ",
        )
    dest = Path(settings.uploads_dir) / filename
    dest.write_bytes(payload)
    try:
        return ingest_file(dest, settings=settings)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/ask", response_model=AskResponse)
def ask_question(payload: AskRequest) -> AskResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Пустой вопрос")
    answer, mode, sources = ask(question, top_k=payload.top_k)
    return AskResponse(question=question, answer=answer, mode=mode, sources=sources)
