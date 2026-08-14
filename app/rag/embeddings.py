"""Эмбеддинги через FastEmbed (многоязычная модель под русский текст)."""

from __future__ import annotations

from typing import Protocol

from app.config import Settings, get_settings


class Embedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedEmbedder:
    """Ленивая загрузка модели: первый вызов скачивает веса (~100 МБ)."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(model_name=self.model_name)
        return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model()
        return [vec.tolist() for vec in model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        model = self._get_model()
        return next(model.query_embed([text])).tolist()


_embedder: FastEmbedEmbedder | None = None


def get_embedder(settings: Settings | None = None) -> FastEmbedEmbedder:
    global _embedder
    settings = settings or get_settings()
    if _embedder is None or _embedder.model_name != settings.embedding_model:
        _embedder = FastEmbedEmbedder(settings.embedding_model)
    return _embedder
