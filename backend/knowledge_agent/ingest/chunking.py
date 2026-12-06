"""Configurable chunking strategies: section (structure-aware), fixed, sliding (overlapping)."""
from __future__ import annotations

from dataclasses import dataclass

from .parsers import Section


@dataclass
class Piece:
    text: str
    section: str
    page: int | None


def _windows(words: list[str], size: int, step: int) -> list[str]:
    out, i = [], 0
    while i < len(words):
        out.append(" ".join(words[i : i + size]))
        if i + size >= len(words):
            break
        i += step
    return out


def chunk(sections: list[Section], strategy: str = "section", size: int = 700, overlap: int = 120) -> list[Piece]:
    """size/overlap are in characters; converted to ~words (6 chars/word) for windowing."""
    wsize, woverlap = max(20, size // 6), max(0, overlap // 6)
    if strategy == "section":
        out: list[Piece] = []
        for s in sections:
            paras = [p.strip() for p in s.text.split("\n\n") if p.strip()] or [s.text]
            buf = ""
            for p in paras:
                if buf and len(buf) + len(p) > size:
                    out.append(Piece(buf, s.heading, s.page))
                    buf = ""
                if len(p) > size:  # oversized paragraph: fall back to word windows
                    out.extend(Piece(w, s.heading, s.page) for w in _windows(p.split(), wsize, wsize))
                else:
                    buf = f"{buf}\n\n{p}".strip()
            if buf:
                out.append(Piece(buf, s.heading, s.page))
        return out
    if strategy in ("fixed", "sliding"):
        step = wsize if strategy == "fixed" else max(1, wsize - woverlap)
        out = []
        for s in sections:  # windows never cross sections, so citations stay precise
            out.extend(Piece(w, s.heading, s.page) for w in _windows(s.text.split(), wsize, step))
        return out
    raise ValueError(f"unknown chunk strategy {strategy!r}")
