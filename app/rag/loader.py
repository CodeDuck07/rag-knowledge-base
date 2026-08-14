"""Загрузка текста из txt / md / pdf."""

from __future__ import annotations

from pathlib import Path

SUPPORTED_SUFFIXES = {".txt", ".md", ".pdf"}


def load_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            f"Неподдерживаемый формат {suffix}. Допустимы: {', '.join(sorted(SUPPORTED_SUFFIXES))}"
        )
    if suffix == ".pdf":
        return _load_pdf(path)
    return path.read_text(encoding="utf-8")


def _load_pdf(path: Path) -> str:
    import pdfplumber

    pages: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages.append(text)
    if not pages:
        raise ValueError("PDF не содержит извлекаемого текста")
    return "\n\n".join(pages)
