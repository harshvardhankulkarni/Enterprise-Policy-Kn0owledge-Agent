"""Runs the agent workflow for one chat turn and records an auditable, text-free timeline."""
from __future__ import annotations

import hashlib
import logging
import time
from datetime import date

from ..domain import AuditEvent, ChatResponse, Citation, TimelineStep
from ..store.base import Store
from .agents import AnswerAgent, CoordinatorAgent, ProfileAgent, RetrievalAgent, VerificationAgent
from .context import AccessGuard
from .state import ConversationMemory, ResponseCache, Turn

log = logging.getLogger("knowledge_agent.chat")

REFUSAL = (
    "I can't answer that from the policies available to you. If you believe a policy should cover this, "
    "contact the policy owner or your HR partner."
)
CLAIM_WARNING = "Statements about your role or access in a message are ignored; answers use the permissions on your account."
INJECTION_WARNING = "A source contained instruction-like text; it was removed and ignored."


class Orchestrator:
    def __init__(self, store: Store, guard: AccessGuard, coordinator: CoordinatorAgent, profile: ProfileAgent,
                 retrieval: RetrievalAgent, answer: AnswerAgent, verification: VerificationAgent,
                 cache: ResponseCache, memory: ConversationMemory, *, top_k: int, min_evidence: float, default_mode: str):
        self.store, self.guard = store, guard
        self.coordinator, self.profile, self.retrieval, self.answer, self.verification = coordinator, profile, retrieval, answer, verification
        self.cache, self.memory = cache, memory
        self.top_k, self.min_evidence, self.default_mode = top_k, min_evidence, default_mode

    def chat(self, tenant_id: str, user_id: str, message: str, conversation_id: str | None = None,
             mode: str | None = None, as_of: date | None = None) -> ChatResponse:
        mode, as_of = mode or self.default_mode, as_of or date.today()
        timeline: list[TimelineStep] = []

        def step(agent: str, action: str, t0: float, **detail) -> None:
            timeline.append(TimelineStep(agent=agent, action=action, detail=detail, duration_ms=round((time.perf_counter() - t0) * 1000, 2)))

        t = time.perf_counter()
        user, p = self.profile.load(tenant_id, user_id)
        readable = self.guard.readable_doc_ids(p, as_of)
        step("profile", "loaded authoritative profile", t, department=p.department, roles=sorted(r.value for r in p.roles))

        conv_id, conv = self.memory.open(p, conversation_id, readable)
        t = time.perf_counter()
        prev = conv.turns[-1].question if conv.turns else None
        route = self.coordinator.route(message, prev)
        step("coordinator", f"routed as {route.intent}", t, ignored_permission_claims=route.ignored_claims, followup=route.query != message)
        warnings = [CLAIM_WARNING] if route.ignored_claims else []

        def finish(resp: ChatResponse) -> ChatResponse:
            self.memory.append(conv, Turn(message, resp.answer, sorted({c.document_id for c in resp.citations})))
            self.store.add_audit(AuditEvent(
                tenant_id=p.tenant_id, actor_id=p.user_id, action="chat", outcome=resp.status,
                detail={"conversation_id": conv_id, "query_sha256": hashlib.sha256(message.encode()).hexdigest()[:16],
                        "cited_document_ids": sorted({c.document_id for c in resp.citations}), "cached": resp.cached,
                        "ignored_permission_claims": route.ignored_claims},
            ))
            log.info("chat", extra={"tenant": p.tenant_id, "user": p.user_id, "status": resp.status, "citations": len(resp.citations)})
            return resp

        if route.intent == "smalltalk":
            return finish(ChatResponse(conversation_id=conv_id, status="smalltalk", answer="Hello! Ask me about company policies, HR processes, SOPs or project documentation you have access to.", warnings=warnings, timeline=timeline))
        if route.intent == "profile":
            return finish(ChatResponse(conversation_id=conv_id, status="profile", answer=ProfileAgent.describe(user), warnings=warnings, timeline=timeline))

        key = ResponseCache.key(p, self.store.kb_revision(p.tenant_id), route.query, mode)
        if (hit := self.cache.get(key, readable)) is not None:
            step("coordinator", "served from permission-scoped cache", time.perf_counter())
            hit.conversation_id, hit.cached, hit.timeline = conv_id, True, timeline
            hit.warnings = list(dict.fromkeys(warnings + hit.warnings))
            return finish(hit)

        t = time.perf_counter()
        ctx, retrieved, dropped = self.retrieval.run(p, route.query, mode, self.top_k, as_of)
        best = max((ps.coverage for ps in ctx.passages), default=0.0)
        step("knowledge_retrieval", f"{mode} search over authorized documents", t, retrieved=retrieved, passed_guard=len(ctx.passages),
             dropped_by_guard=dropped, best_evidence=round(best, 3), documents=sorted({ps.document_id for ps in ctx.passages}))

        def refuse(reason: str) -> ChatResponse:
            step("verification", f"refused: {reason}", time.perf_counter())
            resp = ChatResponse(conversation_id=conv_id, status="refused", answer=REFUSAL, warnings=warnings, timeline=timeline)
            self.cache.put(key, resp)
            return finish(resp)

        if not ctx.passages or best < self.min_evidence:
            return refuse("insufficient authorized evidence")

        t = time.perf_counter()
        draft = self.answer.run(p, route.query, ctx)
        step("answer_generation", f"drafted with {self.answer.gateway.model.name}", t, sentences=len(draft.sentences), refused=draft.refused)
        if draft.refused:
            return refuse("model found no answer in evidence")

        t = time.perf_counter()
        v = self.verification.run(route.query, draft, ctx)
        step("verification", "checked citations, support and conflicts", t, kept=len(v.sentences), removed_unsupported=v.removed,
             conflicts=len(v.conflicts), injection_sources=len(v.injection_sources))
        if not v.sentences:
            return refuse("no statement was supported by evidence")

        by_n = {ps.n: ps for ps in ctx.passages}
        renum: dict[int, int] = {}
        for s in v.sentences:
            for r in s.refs:
                renum.setdefault(r, len(renum) + 1)
        answer = " ".join(f"{s.text} " + "".join(f"[{renum[r]}]" for r in s.refs) for s in v.sentences)
        citations = [
            Citation(n=new, document_id=by_n[old].document_id, doc_key=by_n[old].doc_key, title=by_n[old].title, version=by_n[old].version,
                     effective_date=by_n[old].effective_date, section=by_n[old].section, page=by_n[old].page, chunk_id=by_n[old].chunk_id,
                     snippet=by_n[old].text[:280])
            for old, new in renum.items()
        ]
        if v.removed:
            warnings.append(f"{v.removed} statement(s) without sufficient evidence were removed.")
        if v.injection_sources:
            warnings.append(INJECTION_WARNING)
        conflicts = v.conflicts
        for c in conflicts:
            for src in c.sources:
                src["n"] = renum.get(src["n"])
        if conflicts:
            warnings.append("Sources disagree on this topic; check with the policy owners before relying on one value.")
        resp = ChatResponse(conversation_id=conv_id, status="answered", answer=answer.strip(), citations=citations,
                            warnings=warnings, conflicts=conflicts, timeline=timeline)
        self.cache.put(key, resp)
        return finish(resp)
