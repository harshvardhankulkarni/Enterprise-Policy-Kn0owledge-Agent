"""AuthorizedContext: the only object that may carry document text to a model.

AccessGuard.seal() re-checks every retrieved chunk against fresh document metadata with the
deterministic policy, sanitizes it, and stamps the result with the caller's fingerprint.
ModelGateway (models.py) refuses any context that was not sealed for the same principal.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import date

from ..domain import Principal, ScoredChunk
from ..security.access import can_retrieve, current_ids
from ..security.injection import sanitize
from ..store.base import Store

_SEAL = secrets.token_hex(16)  # process-local: contexts cannot be forged by other code paths


class ContextViolation(Exception):
    pass


@dataclass(frozen=True)
class Passage:
    n: int
    chunk_id: str
    document_id: str
    doc_key: str
    title: str
    version: int
    effective_date: date
    department: str
    section: str
    page: int | None
    text: str  # sanitized
    injection_flags: tuple[str, ...]
    score: float
    coverage: float


class AuthorizedContext:
    def __init__(self, seal: str, principal_fp: str, as_of: date, passages: tuple[Passage, ...]):
        if seal != _SEAL:
            raise ContextViolation("AuthorizedContext can only be created by AccessGuard")
        self._seal, self.principal_fp, self.as_of, self.passages = seal, principal_fp, as_of, passages

    @property
    def sealed(self) -> bool:
        return self._seal == _SEAL


class AccessGuard:
    def __init__(self, store: Store):
        self.store = store

    def _current(self, p: Principal, as_of: date):
        docs = {d.id: d for d in self.store.list_documents(p.tenant_id)}
        return docs, current_ids(docs.values(), as_of)

    def seal(self, p: Principal, results: list[ScoredChunk], as_of: date) -> tuple[AuthorizedContext, int]:
        docs, current = self._current(p, as_of)
        passages, dropped = [], 0
        for r in results:
            fresh = docs.get(r.document.id)
            if fresh is None or r.chunk.tenant_id != p.tenant_id or r.chunk.document_id != fresh.id or not can_retrieve(p, fresh, current):
                dropped += 1
                continue
            text, flags = sanitize(r.chunk.text)
            passages.append(Passage(
                n=len(passages) + 1, chunk_id=r.chunk.id, document_id=fresh.id, doc_key=fresh.doc_key, title=fresh.title,
                version=fresh.version, effective_date=fresh.effective_date, department=fresh.department, section=r.chunk.section,
                page=r.chunk.page, text=text, injection_flags=tuple(flags), score=r.score, coverage=r.scores.get("coverage", 0.0),
            ))
        return AuthorizedContext(_SEAL, p.fingerprint, as_of, tuple(passages)), dropped

    def verify(self, p: Principal, ctx: AuthorizedContext) -> None:
        """Called by ModelGateway immediately before any model call."""
        if not isinstance(ctx, AuthorizedContext) or not ctx.sealed:
            raise ContextViolation("unsealed context")
        if ctx.principal_fp != p.fingerprint:
            raise ContextViolation("context sealed for a different principal")
        docs, current = self._current(p, ctx.as_of)
        for ps in ctx.passages:
            d = docs.get(ps.document_id)
            if d is None or not can_retrieve(p, d, current):
                raise ContextViolation(f"passage {ps.chunk_id} no longer authorized")

    def readable_doc_ids(self, p: Principal, as_of: date) -> set[str]:
        docs, current = self._current(p, as_of)
        return {i for i in current if can_retrieve(p, docs[i], current)}
