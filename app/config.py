"""Конфигурация из окружения и .env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "llama3.2"
    llm_timeout_seconds: int = 60

    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    chroma_path: str = str(ROOT_DIR / "chroma_data")
    collection_name: str = "knowledge_base"
    chunk_size: int = 900
    chunk_overlap: int = 150
    top_k: int = 4

    uploads_dir: str = str(ROOT_DIR / "data" / "uploads")
    sample_doc: str = str(ROOT_DIR / "data" / "sample_reglament.txt")
    max_upload_mb: int = 10

    def llm_configured(self) -> bool:
        return bool(self.llm_base_url.strip())

    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
