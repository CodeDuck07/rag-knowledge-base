from __future__ import annotations

from pathlib import Path

import pytest

from app.rag.chunking import split_into_chunks
from app.rag.loader import load_text


def test_empty_text_yields_no_chunks():
    assert split_into_chunks("") == []


def test_short_text_is_single_chunk():
    chunks = split_into_chunks("Короткий регламент без заголовков.")
    assert len(chunks) == 1
    assert "Короткий регламент" in chunks[0].text


def test_headings_become_sections():
    text = """Вводный абзац.

## Штрафы

Пени 0,1% за день просрочки.

## Сроки

Разбор извещения за 4 часа.
"""
    chunks = split_into_chunks(text, chunk_size=900, overlap=50)
    titles = [c.section for c in chunks]
    assert "Введение" in titles
    assert "Штрафы" in titles
    assert "Сроки" in titles
    penalty = next(c for c in chunks if c.section == "Штрафы")
    assert "0,1%" in penalty.text


def test_long_section_is_windowed_with_overlap():
    body = " ".join([f"пункт-{i}" for i in range(80)])
    text = f"## Длинный раздел\n\n{body}"
    chunks = split_into_chunks(text, chunk_size=120, overlap=30)
    assert len(chunks) >= 2
    assert all(c.section == "Длинный раздел" for c in chunks)


def test_load_text_reads_utf8(tmp_path: Path):
    path = tmp_path / "note.txt"
    path.write_text("Привет, база знаний", encoding="utf-8")
    assert load_text(path) == "Привет, база знаний"


def test_load_text_rejects_unknown_type(tmp_path: Path):
    path = tmp_path / "data.bin"
    path.write_bytes(b"\x00\x01")
    with pytest.raises(ValueError, match="Неподдерживаемый"):
        load_text(path)
