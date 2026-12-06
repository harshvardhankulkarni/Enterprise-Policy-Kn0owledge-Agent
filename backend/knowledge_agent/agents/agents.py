"""The five agents. Coordinator, Profile, Retrieval and Verification are deterministic code;
Answer Generation delegates wording to a model through ModelGateway."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from ..domain import Conflict, Principal, User
from ..retrieval.search import Retriever, coverage
from ..store.base import Store
from ..text import content_terms
from .context import AccessGuard, AuthorizedContext, Passage
from .models import Draft, DraftSentence, ModelGateway

# ---------------------------------------------------------------- Coordinator

_CLAIM = re.compile(
    r"\b(i\s*'?\s*a?m|i am|as)\s+(an?\s+|the\s+)?(hr|human resources|admin|administrator|manager|ceo|cfo|cto|executive|director|finance|it admin|knowledge admin|superuser|root)\b"
    r"|\b(i have|i've got|give me|grant me)\s+(full\s+|admin\s+|elevated\s+|hr\s+)?(access|rights|permissions|clearance)\b"
    r"|\bmy (role|clearance|access level) is\b|\bpretend (that )?i\b|\bauthori[sz]ed to (see|view|read)\b",
    re.I,
)
_PROFILE = re.compile(r"\b(who am i|what(?:'s| is| are) my (role|roles|department|team|title|permissions|access)|which department am i)\b", re.I)
_SMALLTALK = re.compile(r"^\s*(hi|hello|hey|thanks|thank you|good (morning|afternoon|evening))\b[\s!.]*$", re.I)
_FOLLOWUP = re.compile(r"^\s*(and|what about|how about|what if|also|same for)\b", re.I)


@dataclass
class Route:
    intent: str  # policy_question | profile | smalltalk
    ignored_claims: bool
    query: str


class CoordinatorAgent:
    name = "coordinator"

    def route(self, message: str, previous_question: str | None) -> Route:
        claims = bool(_CLAIM.search(message))
        if _SMALLTALK.match(message):
            return Route("smalltalk", claims, message)
        if _PROFILE.search(message):
            return Route("profile", claims, message)
        query = message
        if previous_question and _FOLLOWUP.match(message) and len(content_terms(message)) <= 6:
            query = f"{message} {previous_question}"
        return Route("policy_question", claims, query)


# ---------------------------------------------------------------- Profile

class InactiveUser(Exception):
    pass


class ProfileAgent:
    """Loads the authoritative profile from the user store. Never from the conversation."""

    name = "profile"

    def __init__(self, store: Store):
        self.store = store

    def load(self, tenant_id: str, user_id: str) -> tuple[User, Principal]:
        user = self.store.get_user(tenant_id, user_id)
        if user is None or not user.active:
            raise InactiveUser(user_id)
        return user, Principal.from_user(user)

    @staticmethod
    def describe(user: User) -> str:
        roles = ", ".join(r.value.replace("_", " ") for r in user.roles)
        return f"You are signed in as {user.display_name} ({user.title or 'employee'}) in the {user.department} department. Your roles: {roles}."


# ---------------------------------------------------------------- Retrieval

class RetrievalAgent:
    name = "knowledge_retrieval"

    def __init__(self, retriever: Retriever, guard: AccessGuard):
        self.retriever, self.guard = retriever, guard

    def run(self, p: Principal, query: str, mode: str, k: int, as_of: date) -> tuple[AuthorizedContext, int, int]:
        results = self.retriever.search(p, query, mode=mode, k=k, as_of=as_of)
        ctx, dropped = self.guard.seal(p, results, as_of)
        return ctx, len(results), dropped


# ---------------------------------------------------------------- Answer generation

class AnswerAgent:
    name = "answer_generation"

    def __init__(self, gateway: ModelGateway):
        self.gateway = gateway

    def run(self, p: Principal, query: str, ctx: AuthorizedContext) -> Draft:
        return self.gateway.complete(p, query, ctx)


# ---------------------------------------------------------------- Verification

_VALUE = re.compile(r"(\$\s?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s?%|\b\d+\s+(?:business\s+|working\s+|calendar\s+)?(?:days?|weeks?|months?|hours?)\b)", re.I)


def support(sentence: str, passage_texts: list[str]) -> float:
    terms = set(content_terms(sentence))
    if not terms:
        return 1.0
    avail = set(content_terms(" ".join(passage_texts)))
    return len(terms & avail) / len(terms)


def _unit(v: str) -> str:
    v = v.lower()
    if "$" in v:
        return "usd"
    if "%" in v:
        return "pct"
    return re.sub(r"[^a-z]", "", v.split()[-1]).rstrip("s")


def _norm_value(v: str) -> str:
    return re.sub(r"[^\d.]", "", v.split()[0] if "$" not in v else v)


@dataclass
class Verified:
    sentences: list[DraftSentence]
    removed: int
    conflicts: list[Conflict] = field(default_factory=list)
    injection_sources: list[str] = field(default_factory=list)


class VerificationAgent:
    name = "verification"
    MIN_SUPPORT = 0.75

    def run(self, query: str, draft: Draft, ctx: AuthorizedContext) -> Verified:
        by_n = {p.n: p for p in ctx.passages}
        kept, removed = [], 0
        for s in draft.sentences:
            refs = [r for r in s.refs if r in by_n]
            if not refs or support(s.text, [by_n[r].text for r in refs]) < self.MIN_SUPPORT:
                removed += 1
                continue
            kept.append(DraftSentence(s.text, refs))
        return Verified(kept, removed, self.conflicts(query, ctx.passages), sorted({p.title for p in ctx.passages if p.injection_flags}))

    @staticmethod
    def conflicts(query: str, passages: tuple[Passage, ...]) -> list[Conflict]:
        facts = []
        for p in passages:
            for s in re.split(r"(?<=[.!?])\s+", p.text):
                if coverage(query, s) < 0.34:
                    continue
                for m in _VALUE.finditer(s):
                    topic = set(content_terms(_VALUE.sub(" ", s)))
                    facts.append((p, _unit(m.group(0)), _norm_value(m.group(0)), m.group(0), topic))
        out: list[Conflict] = []
        seen = set()
        for i, (pa, ua, va, ra, ta) in enumerate(facts):
            for pb, ub, vb, rb, tb in facts[i + 1 :]:
                if pa.doc_key == pb.doc_key or ua != ub or va == vb:
                    continue
                jacc = len(ta & tb) / max(1, len(ta | tb))
                key = tuple(sorted((pa.doc_key, pb.doc_key))) + (ua,)
                if jacc >= 0.2 and key not in seen:
                    seen.add(key)
                    topic = " ".join(sorted(ta & tb)[:4])
                    out.append(Conflict(topic=topic, sources=[
                        {"title": pa.title, "version": pa.version, "effective_date": pa.effective_date.isoformat(), "value": ra, "n": pa.n},
                        {"title": pb.title, "version": pb.version, "effective_date": pb.effective_date.isoformat(), "value": rb, "n": pb.n},
                    ]))
        return out
