"""FastAPI application: chat, source viewer, knowledge administration, diagnostics, evaluation."""
# No "from __future__ import annotations": FastAPI must resolve the local Annotated alias P at runtime.

import json
import logging
import re
import uuid
from datetime import date
from pathlib import Path, PurePath
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .agents.agents import InactiveUser
from .agents.context import ContextViolation
from .config import Settings, get_settings
from .domain import AuditEvent, ChatResponse, Document, DocStatus, Principal, Role, User, Visibility
from .ingest.parsers import MAX_BYTES, SUPPORTED
from .retrieval.search import MODES
from .security.access import DIAGNOSTIC_ROLES, DOC_ADMIN_ROLES, USER_ADMIN_ROLES, can_read, current_ids
from .security.auth import AuthError
from .services import Services, build_services, seed

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None
    mode: str | None = None


class DemoLogin(BaseModel):
    tenant_id: str
    user_id: str


class AccessUpdate(BaseModel):
    visibility: Visibility
    allowed_departments: list[str] = []
    allowed_roles: list[Role] = []


class UserUpdate(BaseModel):
    roles: list[Role] | None = None
    department: str | None = None
    active: bool | None = None


class DiagnosticsRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    as_user_id: str | None = None
    k: int = Field(default=5, ge=1, le=20)


def _doc_meta(d: Document) -> dict:
    return d.model_dump(mode="json", exclude={"source_path"})


def create_app(settings: Settings | None = None, services: Services | None = None, do_seed: bool = True) -> FastAPI:
    settings = settings or get_settings()
    svc = services or build_services(settings)
    if do_seed:
        seed(svc)

    app = FastAPI(title="Enterprise Policy Knowledge Agent", version="0.1.0")
    app.state.svc = svc
    app.add_middleware(CORSMiddleware, allow_origins=[o for o in settings.cors_origins.split(",") if o], allow_methods=["*"], allow_headers=["Authorization", "Content-Type"])

    def principal(request: Request) -> Principal:
        header = request.headers.get("authorization", "")
        if not header.lower().startswith("bearer "):
            raise HTTPException(401, "missing bearer token")
        try:
            ident = svc.auth.verify(header[7:])
        except AuthError as e:
            raise HTTPException(401, str(e)) from e
        user = svc.store.get_user(ident.tenant_id, ident.subject)
        if user is None or not user.active:
            raise HTTPException(403, "account inactive or unknown")
        return Principal.from_user(user)

    P = Annotated[Principal, Depends(principal)]

    def need(p: Principal, roles: tuple[Role, ...], action: str) -> None:
        if not p.has(*roles):
            svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action=action, outcome="denied"))
            raise HTTPException(403, "insufficient role")

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "store": settings.store, "llm": svc.gateway.model.name, "retrieval_mode": settings.retrieval_mode}

    # ------------------------------------------------------------------ auth
    @app.get("/api/auth/demo-users")
    def demo_users() -> list[dict]:
        if not settings.demo_mode:
            raise HTTPException(404, "demo mode disabled")
        return [{"tenant_id": u.tenant_id, "user_id": u.id, "display_name": u.display_name, "title": u.title, "department": u.department,
                 "roles": [r.value for r in u.roles]} for u in svc.store.all_users() if u.active]

    @app.post("/api/auth/demo-login")
    def demo_login(body: DemoLogin) -> dict:
        if not settings.demo_mode:
            raise HTTPException(404, "demo mode disabled")
        user = svc.store.get_user(body.tenant_id, body.user_id)
        if user is None or not user.active:
            raise HTTPException(401, "unknown demo user")
        svc.store.add_audit(AuditEvent(tenant_id=user.tenant_id, actor_id=user.id, action="login", detail={"method": "demo"}))
        return {"access_token": svc.auth.issue_demo_token(user.tenant_id, user.id), "token_type": "bearer"}

    @app.get("/api/me")
    def me(p: P) -> dict:
        u = svc.store.get_user(p.tenant_id, p.user_id)
        tenant = next((t.name for t in svc.store.list_tenants() if t.id == p.tenant_id), p.tenant_id)
        return {**u.model_dump(mode="json"), "tenant_name": tenant,
                "can": {"manage_documents": p.has(*DOC_ADMIN_ROLES), "manage_users": p.has(*USER_ADMIN_ROLES), "diagnostics": p.has(*DIAGNOSTIC_ROLES), "evaluation": p.has(*DIAGNOSTIC_ROLES)}}

    # ------------------------------------------------------------------ chat
    @app.post("/api/chat", response_model=ChatResponse)
    def chat(body: ChatRequest, p: P) -> ChatResponse:
        if body.mode and body.mode not in MODES:
            raise HTTPException(422, f"mode must be one of {MODES}")
        try:
            return svc.orchestrator.chat(p.tenant_id, p.user_id, body.message, body.conversation_id, body.mode)
        except InactiveUser as e:
            raise HTTPException(403, "account inactive") from e
        except ContextViolation as e:  # permissions changed mid-request: fail closed
            raise HTTPException(409, "permissions changed during the request; retry") from e

    # ------------------------------------------------------------------ source viewer
    @app.get("/api/documents")
    def documents(p: P) -> list[dict]:
        docs = svc.store.list_documents(p.tenant_id)
        cur = current_ids(docs, date.today())
        return [{**_doc_meta(d), "is_current": d.id in cur} for d in docs if can_read(p, d)]

    @app.get("/api/documents/{doc_id}")
    def document(doc_id: str, p: P) -> dict:
        d = svc.store.get_document(p.tenant_id, doc_id)
        if d is None or not can_read(p, d):
            svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="view_document", target=doc_id, outcome="denied"))
            raise HTTPException(404, "document not found")  # same answer for missing and forbidden
        cur = current_ids(svc.store.list_documents(p.tenant_id), date.today())
        chunks = svc.store.get_chunks(p.tenant_id, doc_id)
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="view_document", target=doc_id))
        return {**_doc_meta(d), "is_current": d.id in cur,
                "chunks": [{"id": c.id, "ordinal": c.ordinal, "section": c.section, "page": c.page, "text": c.text} for c in chunks]}

    # ------------------------------------------------------------------ knowledge administration
    @app.get("/api/admin/documents")
    def admin_documents(p: P) -> list[dict]:
        need(p, DOC_ADMIN_ROLES, "admin_list_documents")
        docs = svc.store.list_documents(p.tenant_id)
        cur = current_ids(docs, date.today())
        return [{**_doc_meta(d), "is_current": d.id in cur} for d in docs]

    @app.post("/api/admin/documents", status_code=202)
    async def upload(
        p: P, background: BackgroundTasks, file: UploadFile = File(...), title: str = Form(""), department: str = Form(...),
        visibility: Visibility = Form(Visibility.TENANT), allowed_departments: str = Form(""), allowed_roles: str = Form(""),
        effective_date: str = Form(""), doc_key: str = Form(""),
    ) -> dict:
        need(p, DOC_ADMIN_ROLES, "upload_document")
        name = PurePath(file.filename or "upload").name
        ext = PurePath(name).suffix.lower()
        if ext not in SUPPORTED:
            raise HTTPException(415, f"unsupported type; allowed: {', '.join(SUPPORTED)}")
        data = await file.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "file exceeds 10 MB")
        try:
            roles = [Role(r.strip()) for r in allowed_roles.split(",") if r.strip()]
            eff = date.fromisoformat(effective_date) if effective_date else None
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        safe_key = re.sub(r"[^a-z0-9-]", "-", (doc_key or PurePath(name).stem).lower()).strip("-") or "document"
        folder = settings.upload_dir / p.tenant_id / uuid.uuid4().hex
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / re.sub(r"[^A-Za-z0-9._ -]", "_", name)
        path.write_bytes(data)
        doc = svc.ingestor.register(
            tenant_id=p.tenant_id, filename=name, source_path=str(path), title=title or None, department=department,
            visibility=visibility, allowed_departments=[x.strip() for x in allowed_departments.split(",") if x.strip()],
            allowed_roles=roles, effective_date=eff, doc_key=safe_key,
        )
        background.add_task(svc.ingestor.index, p.tenant_id, doc.id)
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="upload_document", target=doc.id,
                                       detail={"doc_key": doc.doc_key, "version": doc.version, "visibility": doc.visibility.value}))
        return _doc_meta(doc)

    def _admin_doc(p: Principal, doc_id: str) -> Document:
        d = svc.store.get_document(p.tenant_id, doc_id)
        if d is None:
            raise HTTPException(404, "document not found")
        return d

    @app.post("/api/admin/documents/{doc_id}/reindex", status_code=202)
    def reindex(doc_id: str, p: P, background: BackgroundTasks) -> dict:
        need(p, DOC_ADMIN_ROLES, "reindex_document")
        d = _admin_doc(p, doc_id)
        if d.status == DocStatus.DELETED:
            raise HTTPException(409, "document deleted")
        d.status = DocStatus.INDEXING
        svc.store.save_document(d)
        svc.cache.purge_tenant_doc(doc_id)
        background.add_task(svc.ingestor.index, p.tenant_id, doc_id)
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="reindex_document", target=doc_id))
        return _doc_meta(d)

    @app.delete("/api/admin/documents/{doc_id}")
    def delete(doc_id: str, p: P) -> dict:
        need(p, DOC_ADMIN_ROLES, "delete_document")
        d = _admin_doc(p, doc_id)
        d = svc.ingestor.delete(p.tenant_id, doc_id)
        svc.cache.purge_tenant_doc(doc_id)
        svc.memory.purge_doc(doc_id)
        src = Path(d.source_path)
        if settings.upload_dir in src.parents and src.exists():
            src.unlink()
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="delete_document", target=doc_id))
        return _doc_meta(d)

    @app.patch("/api/admin/documents/{doc_id}/access")
    def change_access(doc_id: str, body: AccessUpdate, p: P) -> dict:
        need(p, DOC_ADMIN_ROLES, "change_document_access")
        d = _admin_doc(p, doc_id)
        before = {"visibility": d.visibility.value, "allowed_departments": d.allowed_departments, "allowed_roles": [r.value for r in d.allowed_roles]}
        d.visibility, d.allowed_departments, d.allowed_roles = body.visibility, [x.lower() for x in body.allowed_departments], body.allowed_roles
        svc.store.save_document(d)
        svc.store.bump_revision(p.tenant_id)
        svc.cache.purge_tenant_doc(doc_id)
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="change_document_access", target=doc_id,
                                       detail={"before": before, "after": body.model_dump(mode="json")}))
        return _doc_meta(d)

    # ------------------------------------------------------------------ users and roles
    @app.get("/api/admin/users")
    def users(p: P) -> list[dict]:
        need(p, USER_ADMIN_ROLES, "list_users")
        return [u.model_dump(mode="json") for u in svc.store.list_users(p.tenant_id)]

    @app.patch("/api/admin/users/{user_id}")
    def update_user(user_id: str, body: UserUpdate, p: P) -> dict:
        need(p, USER_ADMIN_ROLES, "update_user")
        u = svc.store.get_user(p.tenant_id, user_id)
        if u is None:
            raise HTTPException(404, "user not found")
        # Roles and department decide content access, so only knowledge admins may change them,
        # and nobody may change their own access. it_admin may only (de)activate other accounts.
        if user_id == p.user_id:
            svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="update_user", target=user_id, outcome="denied"))
            raise HTTPException(403, "you cannot change your own account")
        if (body.roles is not None or body.department is not None) and not p.has(Role.KNOWLEDGE_ADMIN):
            svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="update_user", target=user_id, outcome="denied"))
            raise HTTPException(403, "only knowledge admins can change roles or department")
        before = {"roles": [r.value for r in u.roles], "department": u.department, "active": u.active}
        if body.roles is not None:
            u.roles = body.roles
        if body.department is not None:
            u.department = body.department.lower()
        if body.active is not None:
            u.active = body.active
        u.acl_version += 1  # changes every cache key and conversation fingerprint for this user
        svc.store.upsert_user(u)
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="update_user", target=user_id,
                                       detail={"before": before, "after": body.model_dump(mode="json", exclude_none=True)}))
        return u.model_dump(mode="json")

    @app.get("/api/admin/audit")
    def audit(p: P, limit: int = 100) -> list[dict]:
        need(p, USER_ADMIN_ROLES, "view_audit")
        return [e.model_dump(mode="json") for e in svc.store.list_audit(p.tenant_id, min(limit, 500))]

    # ------------------------------------------------------------------ diagnostics and evaluation
    @app.post("/api/admin/diagnostics")
    def diagnostics(body: DiagnosticsRequest, p: P) -> dict:
        """Scores and ids per retrieval mode; never chunk text. Simulation is limited to the admin's tenant."""
        need(p, DIAGNOSTIC_ROLES, "diagnostics")
        target = p
        if body.as_user_id:
            u = svc.store.get_user(p.tenant_id, body.as_user_id)
            if u is None:
                raise HTTPException(404, "user not found")
            target = Principal.from_user(u)
        readable = svc.guard.readable_doc_ids(target, date.today())
        out = {"as_user": target.user_id, "department": target.department, "roles": sorted(r.value for r in target.roles),
               "tenant_chunks": svc.store.count_chunks(p.tenant_id), "readable_documents": len(readable), "modes": {}}
        for mode in MODES:
            res = svc.retriever.search(target, body.query, mode=mode, k=body.k)
            # Titles/sections the admin cannot read themselves are redacted when simulating another user.
            out["modes"][mode] = [{"rank": i + 1, "document_id": r.document.id, "version": r.document.version,
                                   "title": r.document.title if can_read(p, r.document) else "[restricted document]",
                                   "section": r.chunk.section if can_read(p, r.document) else "[restricted]",
                                   "chunk_id": r.chunk.id, "score": round(r.score, 4),
                                   "scores": {k: round(v, 4) for k, v in r.scores.items()}} for i, r in enumerate(res)]
        svc.store.add_audit(AuditEvent(tenant_id=p.tenant_id, actor_id=p.user_id, action="diagnostics", target=target.user_id))
        return out

    @app.get("/api/admin/evaluation")
    def evaluation(p: P) -> dict:
        need(p, DIAGNOSTIC_ROLES, "evaluation")
        if not settings.eval_report.exists():
            raise HTTPException(404, "no benchmark report; run `python -m knowledge_agent.evaluation`")
        return json.loads(settings.eval_report.read_text(encoding="utf-8"))

    return app


def app_factory() -> FastAPI:  # uvicorn knowledge_agent.main:app_factory --factory
    return create_app()
