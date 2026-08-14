from __future__ import annotations

from pathlib import Path

from app.config import Settings
from app.rag.qa import extractive_answer, generate_answer
from app.rag.service import ask, ingest_file
from app.rag.store import collection_count
from app.schemas import SourceChunk


class FakeEmbedder:
    """Детерминированные векторы без скачивания модели — для CI."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [_vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return _vec(text)


def _vec(text: str) -> list[float]:
    vec = [0.0] * 32
    lowered = text.lower()
    for ch in lowered:
        vec[ord(ch) % 32] += 1.0
    # лёгкий буст по ключевым словам, чтобы вопрос про штрафы попадал в нужный чанк
    keywords = ("штраф", "пени", "неустойк", "срок", "нмцк", "исполнител")
    for i, word in enumerate(keywords):
        if word in lowered:
            vec[i] += 8.0
    return vec


def _settings(tmp_path: Path) -> Settings:
    chroma = tmp_path / "chroma"
    chroma.mkdir()
    return Settings(
        chroma_path=str(chroma),
        collection_name="test_kb",
        chunk_size=500,
        chunk_overlap=40,
        top_k=3,
        llm_base_url="",
        sample_doc="",
    )


def test_extractive_answer_without_sources():
    text = extractive_answer("вопрос", [])
    assert "нет документов" in text.lower() or "Загрузите" in text


def test_generate_answer_falls_back_without_llm():
    sources = [
        SourceChunk(
            chunk_id="1",
            source="reg.txt",
            section="Штрафы",
            score=0.9,
            text="Пени 0,1% за каждый день просрочки.",
        )
    ]
    settings = Settings(llm_base_url="")
    answer, mode = generate_answer("Какие пени?", sources, settings=settings)
    assert mode == "extractive"
    assert "0,1%" in answer


def test_ingest_and_ask_retrieves_penalties(tmp_path: Path):
    doc = tmp_path / "reglament.txt"
    doc.write_text(
        """## Требования к исполнителю

Нужны два аналогичных контракта за 3 года.

## Штрафы и пени

Пени за просрочку исполнения: 0,1% от цены этапа за каждый день.
Штраф за качество: 5% стоимости этапа.
""",
        encoding="utf-8",
    )
    settings = _settings(tmp_path)
    embedder = FakeEmbedder()
    result = ingest_file(doc, settings=settings, embedder=embedder)
    assert result.chunks >= 2

    answer, mode, sources = ask(
        "Какие штрафы за просрочку?",
        settings=settings,
        embedder=embedder,
    )
    assert mode == "extractive"
    joined = " ".join(s.text for s in sources)
    assert "0,1%" in joined or "0,1%" in answer
    assert any(
        "Штраф" in (s.section or "") or "штраф" in s.text.lower() for s in sources
    )


def test_reingest_same_file_does_not_duplicate(tmp_path: Path):
    doc = tmp_path / "reglament.txt"
    doc.write_text("## Штрафы\n\nПени 0,1% за день.\n", encoding="utf-8")
    settings = _settings(tmp_path)
    embedder = FakeEmbedder()
    first = ingest_file(doc, settings=settings, embedder=embedder)
    second = ingest_file(doc, settings=settings, embedder=embedder)
    assert first.chunks == second.chunks
    assert collection_count(settings) == first.chunks
