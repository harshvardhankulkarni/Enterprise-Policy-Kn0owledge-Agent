"""Core domain models shared by every layer."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, Enum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    HR = "hr"
    FINANCE = "finance"
    IT_ADMIN = "it_admin"
    KNOWLEDGE_ADMIN = "knowledge_admin"


class Visibility(str, Enum):
    TENANT = "tenant"  # every active user of the tenant
    DEPARTMENT = "department"  # allowed_departments OR allowed_roles
    RESTRICTED = "restricted"  # allowed_roles AND (allowed_departments empty or matching)


class DocStatus(str, Enum):
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"
    DELETED = "deleted"


class Tenant(BaseModel):
    id: str
    name: str


class User(BaseModel):
    id: str
    tenant_id: str
    username: str
    display_name: str
    department: str
    roles: list[Role]
    title: str = ""
    active: bool = True
    acl_version: int = 1  # bumped on every role/department/active change


@dataclass(frozen=True)
class Principal:
    """The authenticated caller. Built only from a verified token plus the user record."""

    tenant_id: str
    user_id: str
    username: str
    department: str
    roles: frozenset[Role]
    acl_version: int

    @classmethod
    def from_user(cls, user: User) -> "Principal":
        return cls(user.tenant_id, user.id, user.username, user.department, frozenset(user.roles), user.acl_version)

    def has(self, *roles: Role) -> bool:
        return bool(self.roles.intersection(roles))

    @property
    def fingerprint(self) -> str:
        raw = "|".join([self.tenant_id, self.user_id, self.department, ",".join(sorted(r.value for r in self.roles)), str(self.acl_version)])
        return hashlib.sha256(raw.encode()).hexdigest()[:24]


class Document(BaseModel):
    id: str
    tenant_id: str
    doc_key: str  # stable identity shared by all versions of one policy
    title: str
    version: int = 1
    department: str
    visibility: Visibility = Visibility.TENANT
    allowed_departments: list[str] = Field(default_factory=list)
    allowed_roles: list[Role] = Field(default_factory=list)
    effective_date: date
    status: DocStatus = DocStatus.INDEXING
    source_path: str = ""
    media_type: str = "text/markdown"
    chunk_count: int = 0
    injection_flags: list[str] = Field(default_factory=list)
    error: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Chunk(BaseModel):
    id: str
    tenant_id: str
    document_id: str
    ordinal: int
    text: str
    section: str = ""
    page: int | None = None
    embedding: list[float] = Field(default_factory=list, repr=False)


@dataclass
class ScoredChunk:
    chunk: Chunk
    document: Document
    score: float
    scores: dict[str, float] = field(default_factory=dict)


class AuditEvent(BaseModel):
    tenant_id: str
    actor_id: str
    action: str
    target: str = ""
    outcome: str = "ok"
    detail: dict[str, Any] = Field(default_factory=dict)  # ids and counts only, never document text
    at: datetime = Field(default_factory=utcnow)


class Citation(BaseModel):
    n: int
    document_id: str
    doc_key: str
    title: str
    version: int
    effective_date: date
    section: str
    page: int | None
    chunk_id: str
    snippet: str


class TimelineStep(BaseModel):
    agent: str
    action: str
    detail: dict[str, Any] = Field(default_factory=dict)
    duration_ms: float = 0.0


class Conflict(BaseModel):
    topic: str
    sources: list[dict[str, Any]]


class ChatResponse(BaseModel):
    conversation_id: str
    status: str  # answered | refused | profile | smalltalk
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    conflicts: list[Conflict] = Field(default_factory=list)
    timeline: list[TimelineStep] = Field(default_factory=list)
    cached: bool = False


def today() -> date:
    return date.today()
