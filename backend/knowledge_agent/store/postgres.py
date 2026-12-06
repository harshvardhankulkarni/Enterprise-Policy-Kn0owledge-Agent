"""PostgreSQL + pgvector store. Authorization is a SQL predicate inside every search query, and
row-level security (app.tenant_id) isolates tenants underneath it."""
from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from ..domain import AuditEvent, Chunk, Document, Principal, ScoredChunk, Tenant, User
from ..security.access import SQL_READ_PREDICATE, sql_params

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"

DOC_COLS = "id, tenant_id, doc_key, title, version, department, visibility, allowed_departments, allowed_roles, effective_date, status, source_path, media_type, chunk_count, injection_flags, error, created_at, updated_at"


def _vec(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in v) + "]"


def migrate(url: str) -> list[str]:
    applied: list[str] = []
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
        done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
        for f in sorted(MIGRATIONS.glob("*.sql")):
            if f.name in done:
                continue
            with conn.transaction():
                conn.execute(f.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (f.name,))
            applied.append(f.name)
    return applied


class PostgresStore:
    def __init__(self, url: str):
        self.url = url

    @contextmanager
    def _tx(self, tenant: str) -> Iterator[psycopg.Connection]:
        with psycopg.connect(self.url, row_factory=dict_row) as conn:
            with conn.transaction():
                conn.execute("SELECT set_config('app.tenant_id', %s, true)", (tenant,))
                yield conn

    # tenants / users
    def upsert_tenant(self, tenant: Tenant) -> None:
        with self._tx(tenant.id) as c:
            c.execute("INSERT INTO tenants (id, name) VALUES (%s, %s) ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name", (tenant.id, tenant.name))

    def list_tenants(self) -> list[Tenant]:
        with self._tx("*") as c:
            return [Tenant(**r) for r in c.execute("SELECT id, name FROM tenants ORDER BY id")]

    def upsert_user(self, u: User) -> None:
        with self._tx(u.tenant_id) as c:
            c.execute(
                """INSERT INTO users (tenant_id, id, username, display_name, department, roles, title, active, acl_version)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (tenant_id, id) DO UPDATE SET username=EXCLUDED.username, display_name=EXCLUDED.display_name,
                  department=EXCLUDED.department, roles=EXCLUDED.roles, title=EXCLUDED.title, active=EXCLUDED.active,
                  acl_version=EXCLUDED.acl_version""",
                (u.tenant_id, u.id, u.username, u.display_name, u.department, [r.value for r in u.roles], u.title, u.active, u.acl_version),
            )

    def get_user(self, tenant_id: str, user_id: str) -> User | None:
        with self._tx(tenant_id) as c:
            r = c.execute("SELECT * FROM users WHERE tenant_id=%s AND id=%s", (tenant_id, user_id)).fetchone()
        return User(**r) if r else None

    def list_users(self, tenant_id: str) -> list[User]:
        with self._tx(tenant_id) as c:
            return [User(**r) for r in c.execute("SELECT * FROM users WHERE tenant_id=%s ORDER BY username", (tenant_id,))]

    def all_users(self) -> list[User]:
        with self._tx("*") as c:
            return [User(**r) for r in c.execute("SELECT * FROM users ORDER BY tenant_id, username")]

    # documents / chunks
    def save_document(self, d: Document) -> None:
        with self._tx(d.tenant_id) as c:
            c.execute(
                f"""INSERT INTO documents ({DOC_COLS}) VALUES ({",".join(["%s"] * 18)})
                ON CONFLICT (id) DO UPDATE SET title=EXCLUDED.title, department=EXCLUDED.department, visibility=EXCLUDED.visibility,
                  allowed_departments=EXCLUDED.allowed_departments, allowed_roles=EXCLUDED.allowed_roles,
                  effective_date=EXCLUDED.effective_date, status=EXCLUDED.status, source_path=EXCLUDED.source_path,
                  media_type=EXCLUDED.media_type, chunk_count=EXCLUDED.chunk_count, injection_flags=EXCLUDED.injection_flags,
                  error=EXCLUDED.error, updated_at=EXCLUDED.updated_at""",
                (d.id, d.tenant_id, d.doc_key, d.title, d.version, d.department, d.visibility.value, d.allowed_departments,
                 [r.value for r in d.allowed_roles], d.effective_date, d.status.value, d.source_path, d.media_type,
                 d.chunk_count, d.injection_flags, d.error, d.created_at, d.updated_at),
            )

    def get_document(self, tenant_id: str, doc_id: str) -> Document | None:
        with self._tx(tenant_id) as c:
            r = c.execute(f"SELECT {DOC_COLS} FROM documents WHERE tenant_id=%s AND id=%s", (tenant_id, doc_id)).fetchone()
        return Document(**r) if r else None

    def list_documents(self, tenant_id: str) -> list[Document]:
        with self._tx(tenant_id) as c:
            return [Document(**r) for r in c.execute(f"SELECT {DOC_COLS} FROM documents WHERE tenant_id=%s ORDER BY title, version", (tenant_id,))]

    def replace_chunks(self, tenant_id: str, doc_id: str, chunks: list[Chunk]) -> None:
        with self._tx(tenant_id) as c:
            c.execute("DELETE FROM chunks WHERE tenant_id=%s AND document_id=%s", (tenant_id, doc_id))
            with c.cursor() as cur:
                cur.executemany(
                    "INSERT INTO chunks (id, tenant_id, document_id, ordinal, section, page, text, embedding) VALUES (%s,%s,%s,%s,%s,%s,%s,%s::vector)",
                    [(ch.id, tenant_id, doc_id, ch.ordinal, ch.section, ch.page, ch.text, _vec(ch.embedding)) for ch in chunks],
                )

    def get_chunks(self, tenant_id: str, doc_id: str) -> list[Chunk]:
        with self._tx(tenant_id) as c:
            rows = c.execute("SELECT id, tenant_id, document_id, ordinal, section, page, text FROM chunks WHERE tenant_id=%s AND document_id=%s ORDER BY ordinal", (tenant_id, doc_id))
            return [Chunk(**r) for r in rows]

    def count_chunks(self, tenant_id: str) -> int:
        with self._tx(tenant_id) as c:
            return c.execute("SELECT count(*) AS n FROM chunks WHERE tenant_id=%s", (tenant_id,)).fetchone()["n"]

    def _search(self, p: Principal, score_sql: str, extra: dict, where_extra: str, k: int, as_of: date) -> list[ScoredChunk]:
        params = {**sql_params(p, as_of), **extra, "k": k}
        sql = f"""
            SELECT c.id AS c_id, c.ordinal, c.section, c.page, c.text, {score_sql} AS score, {", ".join("d." + x for x in DOC_COLS.split(", "))}
            FROM chunks c JOIN documents d ON d.id = c.document_id
            WHERE c.tenant_id = %(tenant)s AND {SQL_READ_PREDICATE} {where_extra}
            ORDER BY score DESC LIMIT %(k)s"""
        out = []
        with self._tx(p.tenant_id) as c:
            for r in c.execute(sql, params):
                chunk = Chunk(id=r["c_id"], tenant_id=r["tenant_id"], document_id=r["id"], ordinal=r["ordinal"], section=r["section"], page=r["page"], text=r["text"])
                doc = Document(**{k2: r[k2] for k2 in DOC_COLS.split(", ")})
                out.append(ScoredChunk(chunk, doc, float(r["score"])))
        return out

    def vector_search(self, p: Principal, embedding: list[float], k: int, as_of: date) -> list[ScoredChunk]:
        return self._search(p, "1 - (c.embedding <=> %(q)s::vector)", {"q": _vec(embedding)}, "", k, as_of)

    def keyword_search(self, p: Principal, query: str, k: int, as_of: date) -> list[ScoredChunk]:
        return self._search(
            p, "ts_rank_cd(c.tsv, websearch_to_tsquery('english', %(q)s))", {"q": _or_query(query)},
            "AND c.tsv @@ websearch_to_tsquery('english', %(q)s)", k, as_of,
        )

    # audit / revisions
    def add_audit(self, e: AuditEvent) -> None:
        with self._tx(e.tenant_id) as c:
            c.execute("INSERT INTO audit_log (tenant_id, actor_id, action, target, outcome, detail, at) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (e.tenant_id, e.actor_id, e.action, e.target, e.outcome, json.dumps(e.detail), e.at))

    def list_audit(self, tenant_id: str, limit: int = 100) -> list[AuditEvent]:
        with self._tx(tenant_id) as c:
            rows = c.execute("SELECT tenant_id, actor_id, action, target, outcome, detail, at FROM audit_log WHERE tenant_id=%s ORDER BY id DESC LIMIT %s", (tenant_id, limit))
            return [AuditEvent(**r) for r in rows]

    def kb_revision(self, tenant_id: str) -> int:
        with self._tx(tenant_id) as c:
            r = c.execute("SELECT revision FROM kb_revisions WHERE tenant_id=%s", (tenant_id,)).fetchone()
        return int(r["revision"]) if r else 0

    def bump_revision(self, tenant_id: str) -> int:
        with self._tx(tenant_id) as c:
            r = c.execute(
                "INSERT INTO kb_revisions (tenant_id, revision) VALUES (%s, 1) ON CONFLICT (tenant_id) DO UPDATE SET revision = kb_revisions.revision + 1 RETURNING revision",
                (tenant_id,),
            ).fetchone()
        return int(r["revision"])


def _or_query(query: str) -> str:
    """websearch_to_tsquery ANDs terms; recall needs OR across content terms."""
    from ..text import STOPWORDS, tokenize

    terms = [t for t in tokenize(query) if t not in STOPWORDS and len(t) > 1]
    return " or ".join(terms) if terms else "zzzznomatch"
