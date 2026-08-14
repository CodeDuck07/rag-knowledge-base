"""Генерация ответа: LLM по найденным чанкам или extractive fallback."""

from __future__ import annotations

from app.config import Settings, get_settings
from app.schemas import SourceChunk

SYSTEM_PROMPT = """Ты помощник по внутренней базе знаний компании.
Отвечай только на русском и только на основе переданных фрагментов.
Если во фрагментах нет ответа — прямо скажи, что в базе этого нет, не выдумывай.
В конце коротко укажи, на какие разделы опираешься."""


def build_context(sources: list[SourceChunk]) -> str:
    blocks: list[str] = []
    for i, src in enumerate(sources, start=1):
        heading = src.section or src.source
        blocks.append(f"[{i}] {heading}\n{src.text}")
    return "\n\n".join(blocks)


def extractive_answer(
    question: str,
    sources: list[SourceChunk],
    *,
    preface: str | None = None,
) -> str:
    if not sources:
        return (
            "В базе знаний пока нет документов, по которым можно ответить. "
            "Загрузите регламент через форму или POST /documents."
        )
    header = preface or (
        f"Ниже — наиболее релевантные фрагменты по вопросу «{question}»."
    )
    parts = [header]
    for i, src in enumerate(sources, start=1):
        heading = src.section or src.source
        parts.append(f"{i}. {heading}\n{src.text}")
    return "\n\n".join(parts)


def generate_answer(
    question: str,
    sources: list[SourceChunk],
    settings: Settings | None = None,
) -> tuple[str, str]:
    """Возвращает (answer, mode): mode = llm | extractive | empty."""
    settings = settings or get_settings()
    if not sources:
        return extractive_answer(question, sources), "empty"
    if not settings.llm_configured():
        return (
            extractive_answer(
                question,
                sources,
                preface=(
                    f"Ниже — наиболее релевантные фрагменты по вопросу «{question}». "
                    "LLM не настроена, поэтому показаны цитаты из базы."
                ),
            ),
            "extractive",
        )
    try:
        return _call_llm(question, sources, settings), "llm"
    except Exception as exc:  # noqa: BLE001 — падаем в цитаты, сервис не должен 500
        return (
            extractive_answer(
                question,
                sources,
                preface=(
                    f"Не удалось обратиться к LLM ({exc.__class__.__name__}). "
                    "Показаны найденные фрагменты."
                ),
            ),
            "extractive",
        )


def _call_llm(question: str, sources: list[SourceChunk], settings: Settings) -> str:
    from openai import OpenAI

    client = OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key or "not-needed",
        timeout=settings.llm_timeout_seconds,
    )
    context = build_context(sources)
    completion = client.chat.completions.create(
        model=settings.llm_model,
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Фрагменты базы знаний:\n\n{context}\n\nВопрос: {question}",
            },
        ],
    )
    content = completion.choices[0].message.content
    if not content or not content.strip():
        raise RuntimeError("LLM вернула пустой ответ")
    return content.strip()
