"""Response cache and conversation memory, both permission-scoped.

Cache keys include the tenant, the caller's access fingerprint (roles, department, acl_version)
and the knowledge-base revision; hits are re-validated against current permissions.
Memory is owned by one user; turns whose citations the user can no longer read are dropped.
"""
from __future__ import annotations

import hashlib
import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field

from ..domain import ChatResponse, Principal


class ResponseCache:
    def __init__(self, max_items: int = 500):
        self._d: OrderedDict[str, ChatResponse] = OrderedDict()
        self._lock = threading.Lock()
        self.max_items = max_items

    @staticmethod
    def key(p: Principal, revision: int, query: str, mode: str) -> str:
        norm = " ".join(query.lower().split())
        return hashlib.sha256(f"{p.tenant_id}|{p.fingerprint}|{revision}|{mode}|{norm}".encode()).hexdigest()

    def get(self, key: str, readable_doc_ids: set[str]) -> ChatResponse | None:
        with self._lock:
            hit = self._d.get(key)
            if hit is None:
                return None
            if any(c.document_id not in readable_doc_ids for c in hit.citations):
                del self._d[key]  # permissions changed since caching
                return None
            self._d.move_to_end(key)
            return hit.model_copy(deep=True)

    def put(self, key: str, resp: ChatResponse) -> None:
        with self._lock:
            self._d[key] = resp.model_copy(deep=True)
            while len(self._d) > self.max_items:
                self._d.popitem(last=False)

    def purge_tenant_doc(self, doc_id: str) -> None:
        with self._lock:
            for k in [k for k, v in self._d.items() if any(c.document_id == doc_id for c in v.citations)]:
                del self._d[k]

    def __len__(self) -> int:
        return len(self._d)

    def dump_text(self) -> str:  # for leak tests
        return "\n".join(v.model_dump_json() for v in self._d.values())


@dataclass
class Turn:
    question: str
    answer: str
    cited_doc_ids: list[str]


@dataclass
class Conversation:
    tenant_id: str
    user_id: str
    turns: list[Turn] = field(default_factory=list)


class ConversationMemory:
    def __init__(self, max_turns: int = 20):
        self._c: dict[str, Conversation] = {}
        self._lock = threading.Lock()
        self.max_turns = max_turns

    def open(self, p: Principal, conversation_id: str | None, readable_doc_ids: set[str]) -> tuple[str, Conversation]:
        with self._lock:
            conv = self._c.get(conversation_id or "")
            if conv is None or (conv.tenant_id, conv.user_id) != (p.tenant_id, p.user_id):
                # Unknown or someone else's conversation: start fresh, reveal nothing.
                conversation_id, conv = uuid.uuid4().hex, Conversation(p.tenant_id, p.user_id)
                self._c[conversation_id] = conv
            conv.turns = [t for t in conv.turns if all(d in readable_doc_ids for d in t.cited_doc_ids)]
            return conversation_id, conv

    def append(self, conv: Conversation, turn: Turn) -> None:
        with self._lock:
            conv.turns = (conv.turns + [turn])[-self.max_turns :]

    def purge_doc(self, doc_id: str) -> None:
        with self._lock:
            for conv in self._c.values():
                conv.turns = [t for t in conv.turns if doc_id not in t.cited_doc_ids]

    def dump_text(self) -> str:
        return "\n".join(t.answer for c in self._c.values() for t in c.turns)
