"""Parse PDF, DOCX, TXT and Markdown into sections that keep page/heading provenance."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import date
from pathlib import PurePath

SUPPORTED = {".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".txt": "text/plain", ".md": "text/markdown"}
MAX_BYTES = 10 * 1024 * 1024


class ParseError(ValueError):
    pass


@dataclass
class Section:
    heading: str
    text: str
    page: int | None = None


@dataclass
class Parsed:
    sections: list[Section]
    title: str | None = None
    effective_date: date | None = None
    version: int | None = None
    owner: str | None = None


_META = {
    "effective_date": re.compile(r"^\s*\**effective(?: date)?\**\s*:\s*\**\s*(\d{4}-\d{2}-\d{2})", re.I | re.M),
    "version": re.compile(r"^\s*\**version\**\s*:\s*\**\s*v?(\d+)", re.I | re.M),
    "owner": re.compile(r"^\s*\**owner(?: department)?\**\s*:\s*\**\s*([A-Za-z &]+)", re.I | re.M),
}


def _metadata(full_text: str, parsed: Parsed) -> Parsed:
    if m := _META["effective_date"].search(full_text):
        parsed.effective_date = date.fromisoformat(m.group(1))
    if m := _META["version"].search(full_text):
        parsed.version = int(m.group(1))
    if m := _META["owner"].search(full_text):
        parsed.owner = m.group(1).strip().lower()
    return parsed


def _markdown(text: str) -> Parsed:
    sections, heading, buf, title = [], "Introduction", [], None
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            if "".join(buf).strip():
                sections.append(Section(heading, "\n".join(buf).strip()))
            heading, buf = m.group(2).strip(), []
            if title is None and len(m.group(1)) == 1:
                title = heading
        else:
            buf.append(re.sub(r"^\s*>\s?", "", line))  # blockquote marker is formatting, not content
    if "".join(buf).strip():
        sections.append(Section(heading, "\n".join(buf).strip()))
    return _metadata(text, Parsed(sections, title))


def _plain(text: str) -> Parsed:
    """Plain text: a short line followed by a blank line or underline is treated as a heading."""
    lines = text.splitlines()
    title = next((l.strip() for l in lines if l.strip()), None)
    sections, heading, buf = [], "Introduction", []
    for i, line in enumerate(lines):
        s = line.strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        is_heading = s and len(s) < 70 and not s.endswith((".", ",", ";")) and (re.fullmatch(r"[=-]{3,}", nxt) or s.isupper() or re.match(r"^\d+(\.\d+)*\s+[A-Z]", s))
        if re.fullmatch(r"[=-]{3,}", s):
            continue
        if is_heading:
            if "".join(buf).strip():
                sections.append(Section(heading, "\n".join(buf).strip()))
            heading, buf = s.title() if s.isupper() else s, []
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append(Section(heading, "\n".join(buf).strip()))
    return _metadata(text, Parsed(sections, title))


def _docx(data: bytes) -> Parsed:
    import docx  # python-docx

    d = docx.Document(io.BytesIO(data))
    sections, heading, buf, title, full = [], "Introduction", [], None, []
    for para in d.paragraphs:
        txt = para.text.strip()
        full.append(txt)
        style = (para.style.name or "").lower() if para.style is not None else ""
        if style.startswith("title") or style.startswith("heading"):
            if buf:
                sections.append(Section(heading, "\n".join(buf)))
            heading, buf = txt, []
            if title is None:
                title = txt
        elif txt:
            buf.append(txt)
    if buf:
        sections.append(Section(heading, "\n".join(buf)))
    return _metadata("\n".join(full), Parsed(sections, title))


def _is_pdf_heading(line: str) -> bool:
    words = line.split()
    return 0 < len(words) <= 6 and len(line) < 60 and line[0].isupper() and ":" not in line and not line.rstrip().endswith((".", ",", ";"))


def _pdf(data: bytes) -> Parsed:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    sections, full, heading = [], [], "Introduction"
    for i, page in enumerate(reader.pages, start=1):
        txt = (page.extract_text() or "").strip()
        full.append(txt)
        buf: list[str] = []
        for line in txt.splitlines():
            if _is_pdf_heading(line.strip()):
                if buf:
                    sections.append(Section(heading, "\n".join(buf), page=i))
                heading, buf = line.strip(), []
            elif line.strip():
                buf.append(line.strip())
        if buf:
            sections.append(Section(heading, "\n".join(buf), page=i))
    meta_title = reader.metadata.title if reader.metadata and reader.metadata.title else None
    title = meta_title or (full[0].splitlines()[0] if full and full[0] else None)
    return _metadata("\n".join(full), Parsed(sections, title))


_META_LINE = re.compile(r"^\s*\**\s*(owner(?: department)?|version|effective(?: date)?)\s*\**\s*:.*$", re.I | re.M)


def _strip_meta(parsed: Parsed) -> Parsed:
    """Document-control lines become metadata, not answerable content."""
    for sec in parsed.sections:
        sec.text = re.sub(r"\n{3,}", "\n\n", _META_LINE.sub("", sec.text)).strip()
    parsed.sections = [sec for sec in parsed.sections if sec.text]
    return parsed


def parse(filename: str, data: bytes) -> Parsed:
    ext = PurePath(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ParseError(f"unsupported file type {ext!r}; allowed: {', '.join(SUPPORTED)}")
    if len(data) > MAX_BYTES:
        raise ParseError("file exceeds 10 MB limit")
    try:
        if ext == ".pdf":
            parsed = _pdf(data)
        elif ext == ".docx":
            parsed = _docx(data)
        else:
            text = data.decode("utf-8-sig", errors="replace")
            parsed = _markdown(text) if ext == ".md" else _plain(text)
    except ParseError:
        raise
    except Exception as e:  # corrupt or hostile file: fail the document, not the server
        raise ParseError(f"could not parse {ext} file: {type(e).__name__}") from e
    parsed = _strip_meta(parsed)
    if not parsed.sections:
        raise ParseError("document contains no extractable text")
    return parsed
