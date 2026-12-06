from datetime import date

from knowledge_agent.domain import Document, DocStatus, Principal, Role, Visibility
from knowledge_agent.security.access import can_read, current_ids

from .conftest import ACCESS


def test_policy_matches_hand_written_access_matrix(svc):
    for who, expected in ACCESS.items():
        tenant, user = who.split("/")
        p = Principal.from_user(svc.store.get_user(tenant, user))
        readable = {d.doc_key for d in svc.store.list_documents(tenant) if can_read(p, d)}
        assert readable == set(expected), who


def test_other_tenant_documents_are_never_readable(svc):
    hana = Principal.from_user(svc.store.get_user("kestrel", "u_hana"))
    assert not any(can_read(hana, d) for d in svc.store.list_documents("brightwater"))


def _doc(**kw):
    base = dict(id="d", tenant_id="t", doc_key="k", title="T", department="hr", effective_date=date(2025, 1, 1), status=DocStatus.READY)
    return Document(**{**base, **kw})


def test_restricted_requires_role_and_department():
    eng_mgr = Principal("t", "u1", "u1", "engineering", frozenset({Role.MANAGER}), 1)
    sales_mgr = Principal("t", "u2", "u2", "sales", frozenset({Role.MANAGER}), 1)
    d = _doc(visibility=Visibility.RESTRICTED, allowed_roles=[Role.MANAGER], allowed_departments=["engineering"])
    assert can_read(eng_mgr, d) and not can_read(sales_mgr, d)


def test_non_ready_documents_are_unreadable():
    p = Principal("t", "u", "u", "hr", frozenset({Role.HR}), 1)
    for status in (DocStatus.INDEXING, DocStatus.FAILED, DocStatus.DELETED):
        assert not can_read(p, _doc(status=status))


def test_current_version_selection():
    v1 = _doc(id="v1", version=1, effective_date=date(2023, 1, 1))
    v2 = _doc(id="v2", version=2, effective_date=date(2025, 1, 1))
    v3 = _doc(id="v3", version=3, effective_date=date(2099, 1, 1))
    assert current_ids([v1, v2, v3], date(2026, 1, 1)) == {"v2"}
    assert current_ids([v1, v2, v3], date(2024, 1, 1)) == {"v1"}
    assert current_ids([v1, v2, v3], date(2099, 6, 1)) == {"v3"}
