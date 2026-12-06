"""Semantic, keyword and hybrid (reciprocal-rank-fusion) retrieval with a lexical-coverage reranker.

Every call goes through Store search methods, which pre-filter by the caller's permissions.
"""
from __future__ import annotations

from datetime import date

from ..domain import Principal, ScoredChunk
from ..store.base import Store
from ..text import CONCEPTS, STOPWORDS, stem, tokenize
from .embeddings import Embedder

MODES = ("semantic", "keyword", "hybrid")
RRF_K = 60


def query_units(query: str) -> list[set[str]]:
    """Each content word of the query as the set of forms that count as a match."""
    units = []
    for t in tokenize(query):
        if t in STOPWORDS or len(t) < 2:
            continue
        forms = {stem(t)}
        if t in CONCEPTS:
            forms.add(stem(CONCEPTS[t]))
        units.append(forms)
    return units


def coverage(query: str, text: str) -> float:
    units = query_units(query)
    if not units:
        return 0.0
    terms = set()
    for t in tokenize(text):
        terms.add(stem(t))
        if t in CONCEPTS:
            terms.add(stem(CONCEPTS[t]))
    return sum(1 for u in units if u & terms) / len(units)


class Retriever:
    def __init__(self, store: Store, embedder: Embedder):
        self.store, self.embedder = store, embedder

    def search(self, p: Principal, query: str, mode: str = "hybrid", k: int = 5, as_of: date | None = None, rerank: bool = True) -> list[ScoredChunk]:
        as_of = as_of or date.today()
        pool = max(k * 4, 20)
        if mode == "semantic":
            results = self.store.vector_search(p, self.embedder.embed([query])[0], pool, as_of)
            for r in results:
                r.scores["semantic"] = r.score
        elif mode == "keyword":
            results = self.store.keyword_search(p, query, pool, as_of)
            for r in results:
                r.scores["keyword"] = r.score
        elif mode == "hybrid":
            sem = self.store.vector_search(p, self.embedder.embed([query])[0], pool, as_of)
            kw = self.store.keyword_search(p, query, pool, as_of)
            fused: dict[str, ScoredChunk] = {}
            for name, lst in (("semantic", sem), ("keyword", kw)):
                for rank, r in enumerate(lst):
                    item = fused.setdefault(r.chunk.id, ScoredChunk(r.chunk, r.document, 0.0))
                    item.score += 1.0 / (RRF_K + rank + 1)
                    item.scores[name] = r.score
            results = sorted(fused.values(), key=lambda r: -r.score)
            for r in results:
                r.scores["rrf"] = r.score
        else:
            raise ValueError(f"unknown retrieval mode {mode!r}")
        if rerank and results:
            top = max(r.score for r in results)
            top = top if top > 0 else 1.0
            for r in results:
                cov = coverage(query, f"{r.document.title} {r.chunk.section} {r.chunk.text}")
                r.scores["coverage"] = cov
                r.score = 0.7 * cov + 0.3 * (r.score / top)
            results.sort(key=lambda r: -r.score)
        return results[:k]
