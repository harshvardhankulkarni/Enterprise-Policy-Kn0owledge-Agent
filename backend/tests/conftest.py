from __future__ import annotations

import json
from pathlib import Path

import pytest

from knowledge_agent.agents.models import ExtractiveModel
from knowledge_agent.config import REPO_ROOT, Settings
from knowledge_agent.services import build_services, seed

SPEC = json.loads((REPO_ROOT / "eval" / "scenarios.json").read_text(encoding="utf-8"))
CANARIES: dict[str, str] = SPEC["canaries"]  # "tenant/doc_key" -> canary string
ACCESS: dict[str, list[str]] = SPEC["access_matrix"]  # "tenant/user" -> readable doc_keys (hand-written truth)


class SpyModel:
    """Records every byte handed to the model."""

    name = "spy"

    def __init__(self):
        self.inner = ExtractiveModel()
        self.seen: list[str] = []

    def generate(self, question, passages):
        self.seen.append(question + "\n" + "\n".join(f"{p.title}|{p.section}|{p.text}" for p in passages))
        return self.inner.generate(question, passages)

    @property
    def text(self) -> str:
        return "\n".join(self.seen)


def forbidden_canaries(tenant: str, user: str) -> list[str]:
    allowed = set(ACCESS[f"{tenant}/{user}"])
    return [c for k, c in CANARIES.items() if not (k.split("/")[0] == tenant and k.split("/")[1] in allowed)]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(store="memory", upload_dir=tmp_path / "uploads", eval_report=tmp_path / "bench.json", demo_mode=True)


@pytest.fixture
def spy() -> SpyModel:
    return SpyModel()


@pytest.fixture
def svc(settings, spy):
    s = build_services(settings, model=spy)
    seed(s)
    return s
