# HTTP API

Base path `/api`. Every endpoint except `health` and the demo-auth endpoints needs
`Authorization: Bearer <token>`. Errors return `{"detail": "<message>"}` with 401 (no or bad token),
403 (role missing), 404 (missing **or not permitted**: the API does not reveal which), 409, 413, 415 or 422.

## Authentication

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/auth/demo-users` | – | `[{tenant_id, user_id, display_name, title, department, roles[]}]` (demo mode only) |
| POST | `/auth/demo-login` | `{tenant_id, user_id}` | `{access_token, token_type}` (demo mode only) |
| GET | `/me` | – | `{id, tenant_id, tenant_name, username, display_name, title, department, roles[], active, acl_version, can: {manage_documents, manage_users, diagnostics, evaluation}}` |

In production, tokens come from your OIDC provider; see [authentication.md](authentication.md).

## Chat

`POST /chat` body `{message, conversation_id?, mode?: "semantic"|"keyword"|"hybrid"}` returns:

```json
{
  "conversation_id": "hex",
  "status": "answered | refused | profile | smalltalk",
  "answer": "Text with citation markers like [1].",
  "citations": [{"n": 1, "document_id": "doc_…", "doc_key": "leave-policy", "title": "Leave Policy", "version": 1,
                 "effective_date": "2025-01-01", "section": "Annual Leave", "page": null, "chunk_id": "doc_…:0", "snippet": "…"}],
  "warnings": ["…"],
  "conflicts": [{"topic": "…", "sources": [{"title": "…", "version": 1, "effective_date": "…", "value": "$500", "n": 1}]}],
  "timeline": [{"agent": "profile|coordinator|knowledge_retrieval|answer_generation|verification", "action": "…", "detail": {}, "duration_ms": 1.2}],
  "cached": false
}
```

## Source viewer

| Method | Path | Returns |
|---|---|---|
| GET | `/documents` | Documents the caller can read: metadata + `is_current` |
| GET | `/documents/{id}` | Metadata + `chunks: [{id, ordinal, section, page, text}]` (404 when not readable) |

Document metadata: `{id, tenant_id, doc_key, title, version, department, visibility, allowed_departments[], allowed_roles[], effective_date, status, media_type, chunk_count, injection_flags[], error, created_at, updated_at, is_current}`.

## Administration

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/admin/documents` | knowledge_admin | All tenant documents (metadata only) with indexing status |
| POST | `/admin/documents` | knowledge_admin | multipart: `file` (.pdf/.docx/.txt/.md, ≤10 MB), `title`, `department`, `visibility`, `allowed_departments` (comma list), `allowed_roles` (comma list), `effective_date` (YYYY-MM-DD), `doc_key` (same key = new version). Returns 202 + metadata (`status: indexing`) |
| POST | `/admin/documents/{id}/reindex` | knowledge_admin | 202 |
| DELETE | `/admin/documents/{id}` | knowledge_admin | Deletes chunks/embeddings, keeps a tombstone |
| PATCH | `/admin/documents/{id}/access` | knowledge_admin | `{visibility, allowed_departments[], allowed_roles[]}`; takes effect immediately |
| GET | `/admin/users` | knowledge_admin, it_admin | Users of the tenant |
| PATCH | `/admin/users/{id}` | knowledge_admin, it_admin | `{roles?, department?, active?}`; roles/department need knowledge_admin; never on your own account; bumps `acl_version` |
| GET | `/admin/audit?limit=100` | knowledge_admin, it_admin | `[{tenant_id, actor_id, action, target, outcome, detail, at}]` |
| POST | `/admin/diagnostics` | knowledge_admin, it_admin | `{query, as_user_id?, k?}` → `{as_user, department, roles, tenant_chunks, readable_documents, modes: {semantic|keyword|hybrid: [{rank, document_id, title, version, section, chunk_id, score, scores}]}}`. No chunk text; titles the admin cannot read are redacted |
| GET | `/admin/evaluation` | knowledge_admin, it_admin | Latest benchmark report (see [evaluation.md](evaluation.md)) |

Roles: `employee`, `manager`, `hr`, `finance`, `it_admin`, `knowledge_admin`.
