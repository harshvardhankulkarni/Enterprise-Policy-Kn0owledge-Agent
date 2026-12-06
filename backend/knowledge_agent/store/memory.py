"""In-process store for tests and the zero-dependency demo. Same contract as PostgresStore."""
from __future__ import annotations

import math
import threading
from collections import Counter
from datetime import date

from ..domain import AuditEvent, Chunk, Document, Principal, ScoredChunk, Tenant, User
from ..retrieval.embeddings import cosine
from ..security.access import can_retrieve, current_ids
from ..text import content_terms


class MemoryStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.tenants: dict[str, Tenant] = {}
        self.users: dict[tuple[str, str], User] = {}
        self.docs: dict[str, Document] = {}
        self.chunks: dict[str, list[Chunk]] = {}
        self.audit: list[AuditEvent] = []
        self.revisions: dict[str, int] = {}

    def upsert_tenant(self, tenant: Tenant) -> None:
        self.tenants[tenant.id] = tenant

    def list_tenants(self) -> list[Tenant]:
        return list(self.tenants.values())

    def upsert_user(self, user: User) -> None:
        self.users[(user.tenant_id, user.id)] = user.model_copy(deep=True)

    def get_user(self, tenant_id: str, user_id: str) -> User | None:
        u = self.users.get((tenant_id, user_id))
        return u.model_copy(deep=True) if u else None

    def list_users(self, tenant_id: str) -> list[User]:
        return [u.model_copy(deep=True) for (t, _), u in self.users.items() if t == tenant_id]

    def all_users(self) -> list[User]:
        return [u.model_copy(deep=True) for u in self.users.values()]

    def save_document(self, doc: Document) -> None:
        with self._lock:
            self.docs[doc.id] = doc.model_copy(deep=True)

    def get_document(self, tenant_id: str, doc_id: str) -> Document | None:
        d = self.docs.get(doc_id)
        return d.model_copy(deep=True) if d and d.tenant_id == tenant_id else None

    def list_documents(self, tenant_id: str) -> list[Document]:
        return [d.model_copy(deep=True) for d in self.docs.values() if d.tenant_id == tenant_id]

    def replace_chunks(self, tenant_id: str, doc_id: str, chunks: list[Chunk]) -> None:
        with self._lock:
            assert all(c.tenant_id == tenant_id and c.document_id == doc_id for c in chunks)
            self.chunks[doc_id] = [c.model_copy(deep=True) for c in chunks]

    def get_chunks(self, tenant_id: str, doc_id: str) -> list[Chunk]:
        d = self.docs.get(doc_id)
        if not d or d.tenant_id != tenant_id:
            return []
        return [c.model_copy(deep=True) for c in self.chunks.get(doc_id, [])]

    def count_chunks(self, tenant_id: str) -> int:
        return sum(len(cs) for did, cs in self.chunks.items() if self.docs.get(did) and self.docs[did].tenant_id == tenant_id)

    def _authorized(self, p: Principal, as_of: date) -> list[tuple[Chunk, Document]]:
        with self._lock:
            tenant_docs = [d for d in self.docs.values() if d.tenant_id == p.tenant_id]
            current = current_ids(tenant_docs, as_of)
            return [(c, d) for d in tenant_docs if can_retrieve(p, d, current) for c in self.chunks.get(d.id, [])]

    def vector_search(self, p: Principal, embedding: list[float], k: int, as_of: date) -> list[ScoredChunk]:
        scored = [ScoredChunk(c.model_copy(), d.model_copy(), cosine(embedding, c.embedding)) for c, d in self._authorized(p, as_of)]
        return sorted(scored, key=lambda s: -s.score)[:k]

    def keyword_search(self, p: Principal, query: str, k: int, as_of: date) -> list[ScoredChunk]:
        """BM25 whose corpus statistics come only from chunks the caller may read."""
        rows = self._authorized(p, as_of)
        q = set(content_terms(query))
        if not rows or not q:
            return []
        docs_terms = [Counter(content_terms(f"{c.section} {c.text}")) for c, _ in rows]
        n = len(rows)
        avg = sum(sum(t.values()) for t in docs_terms) / n
        df = Counter(term for t in docs_terms for term in t.keys() & q)
        out = []
        for (c, d), tf in zip(rows, docs_terms):
            length = sum(tf.values())
            s = 0.0
            for term in q & tf.keys():
                idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
                s += idf * tf[term] * 2.2 / (tf[term] + 1.2 * (0.25 + 0.75 * length / avg))
            if s > 0:
                out.append(ScoredChunk(c.model_copy(), d.model_copy(), s))
        return sorted(out, key=lambda x: -x.score)[:k]

    def add_audit(self, event: AuditEvent) -> None:
        self.audit.append(event)

    def list_audit(self, tenant_id: str, limit: int = 100) -> list[AuditEvent]:
        return [e for e in reversed(self.audit) if e.tenant_id == tenant_id][:limit]

    def kb_revision(self, tenant_id: str) -> int:
        return self.revisions.get(tenant_id, 0)

    def bump_revision(self, tenant_id: str) -> int:
        with self._lock:
            self.revisions[tenant_id] = self.revisions.get(tenant_id, 0) + 1
            return self.revisions[tenant_id]
