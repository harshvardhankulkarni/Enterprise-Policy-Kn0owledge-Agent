"""Deterministic authorization. This module is the single source of truth for who may read what.

No LLM output, prompt text or user message is ever an input to these functions: only the
Principal (built from a verified token + the user record) and stored document metadata.
"""
from __future__ import annotations

from datetime import date
from typing import Iterable

from ..domain import Document, DocStatus, Principal, Role, Visibility

DOC_ADMIN_ROLES = (Role.KNOWLEDGE_ADMIN,)
USER_ADMIN_ROLES = (Role.KNOWLEDGE_ADMIN, Role.IT_ADMIN)
DIAGNOSTIC_ROLES = (Role.KNOWLEDGE_ADMIN, Role.IT_ADMIN)


class AccessDenied(Exception):
    pass


def can_read(p: Principal, d: Document) -> bool:
    """Content-level read permission (independent of version currency)."""
    if d.tenant_id != p.tenant_id or d.status != DocStatus.READY:
        return False
    if d.visibility == Visibility.TENANT:
        return True
    role_ok = bool(p.roles.intersection(d.allowed_roles))
    dept_ok = p.department in d.allowed_departments
    if d.visibility == Visibility.DEPARTMENT:
        return dept_ok or role_ok
    if d.visibility == Visibility.RESTRICTED:
        return role_ok and (not d.allowed_departments or dept_ok)
    return False


def current_ids(docs: Iterable[Document], as_of: date) -> set[str]:
    """IDs of the current version of each policy: newest READY version already in effect."""
    best: dict[tuple[str, str], Document] = {}
    for d in docs:
        if d.status != DocStatus.READY or d.effective_date > as_of:
            continue
        k = (d.tenant_id, d.doc_key)
        if k not in best or d.version > best[k].version:
            best[k] = d
    return {d.id for d in best.values()}


def can_retrieve(p: Principal, d: Document, current: set[str]) -> bool:
    return d.id in current and can_read(p, d)


# SQL twin of can_read() + currency, used inside the pgvector/full-text queries so that
# unauthorized rows are never ranked, scored or returned. tests/test_postgres.py checks parity.
SQL_READ_PREDICATE = """
  d.tenant_id = %(tenant)s
  AND d.status = 'ready'
  AND (
    d.visibility = 'tenant'
    OR (d.visibility = 'department' AND (%(dept)s = ANY(d.allowed_departments) OR d.allowed_roles && %(roles)s::text[]))
    OR (d.visibility = 'restricted' AND d.allowed_roles && %(roles)s::text[]
        AND (cardinality(d.allowed_departments) = 0 OR %(dept)s = ANY(d.allowed_departments)))
  )
  AND d.effective_date <= %(as_of)s
  AND NOT EXISTS (
    SELECT 1 FROM documents n
    WHERE n.tenant_id = d.tenant_id AND n.doc_key = d.doc_key AND n.status = 'ready'
      AND n.effective_date <= %(as_of)s AND n.version > d.version
  )
"""


def sql_params(p: Principal, as_of: date) -> dict:
    return {"tenant": p.tenant_id, "dept": p.department, "roles": sorted(r.value for r in p.roles), "as_of": as_of}


def require(p: Principal, roles: tuple[Role, ...]) -> None:
    if not p.has(*roles):
        raise AccessDenied("insufficient role")
