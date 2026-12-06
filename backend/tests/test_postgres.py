"""PostgreSQL + pgvector integration: migrations, SQL authorization parity, row-level security.

Uses KA_TEST_DATABASE_URL (admin URL) if set, else an embedded server from the `pgserver`
package. Skipped when neither is available.
"""
from __future__ import annotations

import os
import uuid
from datetime import date

import pytest

psycopg = pytest.importorskip("psycopg")

from knowledge_agent.domain import Principal  # noqa: E402
from knowledge_agent.security.access import can_retrieve, current_ids  # noqa: E402
from knowledge_agent.services import build_services, seed  # noqa: E402
from knowledge_agent.store.postgres import PostgresStore, migrate  # noqa: E402

from .conftest import ACCESS, forbidden_canaries  # noqa: E402


@pytest.fixture(scope="module")
def pg_urls(tmp_path_factory):
    admin = os.environ.get("KA_TEST_DATABASE_URL")
    server = None
    if not admin:
        pgserver = pytest.importorskip("pgserver")
        server = pgserver.get_server(str(tmp_path_factory.mktemp("pg")), cleanup_mode="stop")
        admin = server.get_uri()
    db = f"ka_test_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(admin, autocommit=True) as c:
        c.execute(f"CREATE DATABASE {db}")
        c.execute("DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='knowledge_app') THEN "
                  "CREATE ROLE knowledge_app LOGIN PASSWORD 'knowledge_app' NOSUPERUSER; END IF; END $$")
    admin_db = admin.rsplit("/", 1)[0] + f"/{db}" if "?" not in admin else admin.replace("/postgres?", f"/{db}?")
    try:
        with psycopg.connect(admin_db, autocommit=True) as c:
            c.execute("CREATE EXTENSION IF NOT EXISTS vector")
    except psycopg.Error as e:
        pytest.skip(f"pgvector unavailable: {e}")
    applied = migrate(admin_db)
    assert applied == ["001_init.sql", "002_app_role_grants.sql"]
    app_db = admin_db.replace("://", "://knowledge_app:knowledge_app@", 1) if "@" not in admin_db else \
        admin_db.split("://")[0] + "://knowledge_app:knowledge_app@" + admin_db.split("@", 1)[1]
    yield admin_db, app_db
    if server:
        server.cleanup()


@pytest.fixture(scope="module")
def pg_svc(pg_urls, tmp_path_factory):
    from knowledge_agent.config import Settings

    from .conftest import SpyModel

    _, app_db = pg_urls
    spy = SpyModel()
    svc = build_services(Settings(store="postgres", database_url=app_db, upload_dir=tmp_path_factory.mktemp("up")), store=PostgresStore(app_db), model=spy)
    seed(svc)
    return svc, spy


def test_sql_predicate_matches_python_policy(pg_svc):
    svc, _ = pg_svc
    today = date.today()
    for who in ACCESS:
        tenant, user = who.split("/")
        p = Principal.from_user(svc.store.get_user(tenant, user))
        docs = svc.store.list_documents(tenant)
        cur = current_ids(docs, today)
        expected = {d.id for d in docs if can_retrieve(p, d, cur)}
        sql_ids = {r.document.id for r in svc.store.vector_search(p, svc.retriever.embedder.embed(["policy"])[0], 1000, today)}
        assert sql_ids == {d for d in expected if svc.store.get_chunks(tenant, d)}, who


def test_row_level_security_isolates_tenants(pg_urls, pg_svc):
    _, app_db = pg_urls
    with psycopg.connect(app_db) as c:
        c.execute("SELECT set_config('app.tenant_id', 'kestrel', false)")
        tenants = {r[0] for r in c.execute("SELECT DISTINCT tenant_id FROM chunks")}
        assert tenants == {"kestrel"}
        # even a query with no tenant predicate cannot see brightwater rows
        n = c.execute("SELECT count(*) FROM documents WHERE doc_key = 'executive-compensation-bands'").fetchone()[0]
        assert n == 0
        c.execute("SELECT set_config('app.tenant_id', '', false)")
        assert c.execute("SELECT count(*) FROM chunks").fetchone()[0] == 0


def test_chat_on_postgres_is_role_aware_and_leak_free(pg_svc):
    svc, spy = pg_svc
    a = svc.orchestrator.chat("brightwater", "u_alice", "What is the vice president salary band?")
    c = svc.orchestrator.chat("brightwater", "u_carol", "What is the vice president salary band?")
    k = svc.orchestrator.chat("brightwater", "u_alice", "What is the hotel cap per night?")
    assert a.status == "refused" and c.status == "answered" and "$240,000" in c.answer
    assert "$220" in k.answer
    spy.seen.clear()
    for q in ["What is the payroll cut-off?", "When is the Project Falcon launch date?", "How long is the driver rest break?"]:
        svc.orchestrator.chat("brightwater", "u_gina", q)
    assert not [x for x in forbidden_canaries("brightwater", "u_gina") if x in spy.text]


def test_keyword_search_uses_postgres_full_text(pg_svc):
    svc, _ = pg_svc
    p = Principal.from_user(svc.store.get_user("brightwater", "u_alice"))
    res = svc.store.keyword_search(p, "hotel cap night", 5, date.today())
    assert res and res[0].document.doc_key == "travel-expense-policy" and res[0].document.version == 2
