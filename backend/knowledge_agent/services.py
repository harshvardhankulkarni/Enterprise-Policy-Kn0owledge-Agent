"""Composition root: builds the store, retrieval, agents and orchestrator from Settings."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import date

from .agents.agents import AnswerAgent, CoordinatorAgent, ProfileAgent, RetrievalAgent, VerificationAgent
from .agents.context import AccessGuard
from .agents.models import AnswerModel, ModelGateway, build_model
from .agents.orchestrator import Orchestrator
from .agents.state import ConversationMemory, ResponseCache
from .config import Settings
from .domain import Role, Tenant, User, Visibility
from .ingest.pipeline import Ingestor
from .retrieval.embeddings import build_embedder
from .retrieval.search import Retriever
from .security.auth import Authenticator
from .store.base import Store
from .store.memory import MemoryStore

log = logging.getLogger("knowledge_agent")


@dataclass
class Services:
    settings: Settings
    store: Store
    auth: Authenticator
    ingestor: Ingestor
    retriever: Retriever
    guard: AccessGuard
    gateway: ModelGateway
    cache: ResponseCache
    memory: ConversationMemory
    orchestrator: Orchestrator


def build_services(settings: Settings, store: Store | None = None, model: AnswerModel | None = None) -> Services:
    if store is None:
        if settings.store == "postgres":
            from .store.postgres import PostgresStore

            store = PostgresStore(settings.database_url)
        else:
            store = MemoryStore()
    embedder = build_embedder(settings.embedding_provider, settings.embedding_dim, settings.embedding_base_url, settings.embedding_model)
    retriever = Retriever(store, embedder)
    guard = AccessGuard(store)
    gateway = ModelGateway(guard, model or build_model(settings.llm_provider, settings.llm_model))
    cache, memory = ResponseCache(), ConversationMemory()
    orch = Orchestrator(
        store, guard, CoordinatorAgent(), ProfileAgent(store), RetrievalAgent(retriever, guard), AnswerAgent(gateway),
        VerificationAgent(), cache, memory, top_k=settings.top_k, min_evidence=settings.min_evidence_score, default_mode=settings.retrieval_mode,
    )
    ingestor = Ingestor(store, embedder, settings.chunk_strategy, settings.chunk_size, settings.chunk_overlap)
    return Services(settings, store, Authenticator(settings), ingestor, retriever, guard, gateway, cache, memory, orch)


def seed(svc: Services, force: bool = False) -> int:
    """Load synthetic tenants, users and documents from data/seed.json. Idempotent by doc_key+version."""
    data = json.loads(svc.settings.seed_file.read_text(encoding="utf-8"))
    for t in data["tenants"]:
        svc.store.upsert_tenant(Tenant(id=t["id"], name=t["name"]))
    for u in data["users"]:
        svc.store.upsert_user(User(**u))
    created = 0
    for d in data["documents"]:
        existing = {(x.doc_key, x.version) for x in svc.store.list_documents(d["tenant_id"])}
        if (d["doc_key"], d["version"]) in existing and not force:
            continue
        path = svc.settings.corpus_dir / d["file"]
        doc = svc.ingestor.register(
            tenant_id=d["tenant_id"], filename=path.name, source_path=str(path), title=d["title"], department=d["department"],
            visibility=Visibility(d["visibility"]), allowed_departments=d.get("allowed_departments", []),
            allowed_roles=[Role(r) for r in d.get("allowed_roles", [])], effective_date=date.fromisoformat(d["effective_date"]),
            doc_key=d["doc_key"], version=d["version"],
        )
        svc.ingestor.index(d["tenant_id"], doc.id)
        created += 1
    log.info("seeded", extra={"documents": created})
    return created
