"""Embedding providers. 'hashing' is offline and deterministic; 'openai_compatible' calls any
/v1/embeddings endpoint (Ollama, vLLM, LM Studio, OpenAI)."""
from __future__ import annotations

import hashlib
import math
import os
from typing import Protocol

import httpx

from ..text import concept_terms


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashingEmbedder:
    """Feature-hashed bag of stemmed words + concepts + character trigrams, L2-normalised.

    shortcut: lexical-semantic baseline only; set KA_EMBEDDING_PROVIDER=openai_compatible
    for real semantic embeddings.
    """

    def __init__(self, dim: int = 384):
        self.dim = dim

    def _features(self, text: str) -> list[tuple[str, float]]:
        feats: list[tuple[str, float]] = []
        for t in concept_terms(text):
            feats.append(("w:" + t, 1.0))
            padded = f"#{t}#"
            feats.extend(("c:" + padded[i : i + 3], 0.25) for i in range(len(padded) - 2))
        return feats

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            v = [0.0] * self.dim
            for feat, w in self._features(text):
                h = hashlib.blake2b(feat.encode(), digest_size=8).digest()
                idx = int.from_bytes(h[:4], "little") % self.dim
                v[idx] += w if h[4] & 1 else -w
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


class OpenAICompatibleEmbedder:
    def __init__(self, base_url: str, model: str, dim: int):
        self.base_url, self.model, self.dim = base_url.rstrip("/"), model, dim
        self.api_key = os.environ.get("KA_EMBEDDING_API_KEY", "not-needed")

    def embed(self, texts: list[str]) -> list[list[float]]:
        r = httpx.post(
            f"{self.base_url}/embeddings",
            json={"model": self.model, "input": texts},
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=60,
        )
        r.raise_for_status()
        vecs = [row["embedding"] for row in sorted(r.json()["data"], key=lambda x: x["index"])]
        if vecs and len(vecs[0]) != self.dim:
            raise ValueError(f"embedding dim {len(vecs[0])} != KA_EMBEDDING_DIM {self.dim}")
        return [[x / (math.sqrt(sum(y * y for y in v)) or 1.0) for x in v] for v in vecs]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))  # inputs are L2-normalised


def build_embedder(provider: str, dim: int, base_url: str, model: str) -> Embedder:
    if provider == "openai_compatible":
        return OpenAICompatibleEmbedder(base_url, model, dim)
    return HashingEmbedder(dim)
