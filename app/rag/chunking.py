"""Нарезка документа на чанки с учётом структуры регламента."""

from __future__ import annotations

import re
from dataclasses import dataclass

HEADING_RE = re.compile(r"(?m)^(#{1,3}\s+.+)$")
WHITESPACE_RE = re.compile(r"[ \t]+")


@dataclass(frozen=True)
class Chunk:
    text: str
    section: str
    index: int


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = WHITESPACE_RE.sub(" ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_into_chunks(
    text: str,
    chunk_size: int = 900,
    overlap: int = 150,
) -> list[Chunk]:
    """Режет текст по заголовкам, длинные секции — скользящим окном."""
    text = normalize(text)
    if not text:
        return []

    sections = _split_sections(text)
    chunks: list[Chunk] = []
    for section_title, body in sections:
        pieces = _window(body, chunk_size=chunk_size, overlap=overlap)
        for piece in pieces:
            chunks.append(Chunk(text=piece, section=section_title, index=len(chunks)))
    return chunks


def _split_sections(text: str) -> list[tuple[str, str]]:
    matches = list(HEADING_RE.finditer(text))
    if not matches:
        return [("", text)]

    sections: list[tuple[str, str]] = []
    preamble = text[: matches[0].start()].strip()
    if preamble:
        sections.append(("Введение", preamble))

    for i, match in enumerate(matches):
        title = match.group(1).lstrip("#").strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = f"{title}\n\n{text[start:end].strip()}".strip()
        sections.append((title, body))
    return sections


def _window(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]

    overlap = min(overlap, chunk_size // 3)
    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        piece = text[start:end]
        if end < len(text):
            snap = _best_break(piece)
            if snap > chunk_size * 0.45:
                piece = piece[:snap].strip()
                end = start + snap
        piece = piece.strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        next_start = end - overlap
        if next_start <= start:
            next_start = end
        start = next_start
    return pieces


def _best_break(piece: str) -> int:
    for sep in ("\n\n", ". ", "! ", "? ", "; ", "\n", " "):
        idx = piece.rfind(sep)
        if idx > 0:
            return idx + len(sep)
    return len(piece)
