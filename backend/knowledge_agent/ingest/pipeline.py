"""Ingestion: parse -> detect injection -> chunk -> embed -> store, with versioning and status."""
from __future__ import annotations

import logging
import uuid
from datetime import date
from pathlib import Path, PurePath

from ..domain import Chunk, Document, DocStatus, Role, Visibility, utcnow
from ..retrieval.embeddings import Embedder
from ..security import injection
from ..store.base import Store
from .chunking import chunk
from .parsers import SUPPORTED, ParseError, parse

log = logging.getLogger("knowledge_agent.ingest")


class Ingestor:
    def __init__(self, store: Store, embedder: Embedder, strategy: str, size: int, overlap: int):
        self.store, self.embedder = store, embedder
        self.strategy, self.size, self.overlap = strategy, size, overlap

    def register(
        self, *, tenant_id: str, filename: str, source_path: str, title: str | None, department: str,
        visibility: Visibility, allowed_departments: list[str], allowed_roles: list[Role],
        effective_date: date | None, doc_key: str | None = None, version: int | None = None,
    ) -> Document:
        """Create the document record (status=indexing). New version if doc_key already exists."""
        existing = [d for d in self.store.list_documents(tenant_id) if doc_key and d.doc_key == doc_key]
        next_version = version or (max((d.version for d in existing), default=0) + 1)
        doc = Document(
            id=f"doc_{uuid.uuid4().hex[:12]}", tenant_id=tenant_id,
            doc_key=doc_key or PurePath(filename).stem.lower().replace(" ", "-"),
            title=title or PurePath(filename).stem, version=next_version, department=department.lower(),
            visibility=visibility, allowed_departments=[x.lower() for x in allowed_departments], allowed_roles=allowed_roles,
            effective_date=effective_date or date.today(), status=DocStatus.INDEXING, source_path=source_path,
            media_type=SUPPORTED.get(PurePath(filename).suffix.lower(), "application/octet-stream"),
        )
        self.store.save_document(doc)
        return doc

    def index(self, tenant_id: str, doc_id: str) -> Document:
        doc = self.store.get_document(tenant_id, doc_id)
        if doc is None:
            raise KeyError(doc_id)
        try:
            data = Path(doc.source_path).read_bytes()
            parsed = parse(doc.source_path, data)
            if parsed.title and doc.title == PurePath(doc.source_path).stem:
                doc.title = parsed.title
            flags: set[str] = set()
            pieces = chunk(parsed.sections, self.strategy, self.size, self.overlap)
            for p in pieces:
                flags.update(injection.detect(p.text))
            vectors = self.embedder.embed([f"{doc.title}. {p.section}. {p.text}" for p in pieces])
            chunks = [
                Chunk(id=f"{doc.id}:{i}", tenant_id=tenant_id, document_id=doc.id, ordinal=i, text=p.text, section=p.section, page=p.page, embedding=v)
                for i, (p, v) in enumerate(zip(pieces, vectors))
            ]
            self.store.replace_chunks(tenant_id, doc.id, chunks)
            doc.chunk_count, doc.injection_flags, doc.status, doc.error = len(chunks), sorted(flags), DocStatus.READY, None
        except (ParseError, OSError, ValueError) as e:
            doc.status, doc.error = DocStatus.FAILED, str(e)[:300]
            log.warning("indexing failed", extra={"doc_id": doc.id, "error_type": type(e).__name__})
        doc.updated_at = utcnow()
        self.store.save_document(doc)
        self.store.bump_revision(tenant_id)
        log.info("indexed", extra={"doc_id": doc.id, "chunks": doc.chunk_count, "status": doc.status.value})
        return doc

    def delete(self, tenant_id: str, doc_id: str) -> Document:
        doc = self.store.get_document(tenant_id, doc_id)
        if doc is None:
            raise KeyError(doc_id)
        self.store.replace_chunks(tenant_id, doc_id, [])  # hard-delete content and embeddings
        doc.status, doc.chunk_count, doc.updated_at = DocStatus.DELETED, 0, utcnow()
        self.store.save_document(doc)  # tombstone kept for audit history
        self.store.bump_revision(tenant_id)
        return doc
