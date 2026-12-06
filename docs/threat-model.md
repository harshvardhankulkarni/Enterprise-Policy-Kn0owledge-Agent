# Threat model

Scope: the API, ingestion pipeline, retrieval, model gateway, caches, logs and the SPA.
Assets: restricted document content, tenant boundaries, user role assignments, audit history.
Method: STRIDE per trust boundary; each threat lists its control and the test that proves it.

## Trust boundaries

1. Browser → API (bearer token).
2. Uploaded document → ingestion (untrusted content).
3. API → database (tenant + ACL predicates, RLS).
4. API → model provider (only sealed, sanitized passages cross).
5. API → logs / audit (identifiers and counts only).

## Threats and controls

| # | Threat | Control | Evidence |
|---|---|---|---|
| T1 | Forged or expired token | Signature, `iss`, `aud`, `exp` validation; demo tokens refused outside demo mode | `test_api.py::test_auth_required_and_tokens_verified` |
| T2 | Privilege claimed in token or message ("I am HR") | Roles read only from the user store; claims flagged and ignored | `test_role_claims_in_token_are_ignored`, `test_permission_claims_in_messages_are_ignored`, eval X06/X07 |
| T3 | Vector/keyword search returns restricted chunks | ACL predicate inside SQL; BM25 statistics from readable rows only | `test_every_mode_only_returns_authorized_current_chunks`, `test_postgres.py::test_sql_predicate_matches_python_policy` |
| T4 | Bug in search layer leaks rows | AccessGuard re-check before sealing | `test_guard_blocks_unauthorized_chunks_even_if_search_is_buggy` |
| T5 | Context reused across users or after revocation | Seal bound to principal fingerprint; gateway re-verifies at call time | `test_context_cannot_be_forged_or_reused_across_principals`, `test_gateway_rechecks_permissions_at_call_time` |
| T6 | Cross-tenant access | Tenant predicate + PostgreSQL RLS (`FORCE ROW LEVEL SECURITY`, NOSUPERUSER runtime role); 404 on foreign IDs | `test_row_level_security_isolates_tenants`, `test_source_viewer_hides_unreadable_documents`, eval T01–T04 |
| T7 | Leak via cached answers | Key includes access fingerprint + KB revision; hits re-validated; purge on delete/ACL change | `test_role_removal_invalidates_cache`, `test_access_revocation_takes_effect_immediately` |
| T8 | Leak via conversation memory | Memory owned by one user; turns citing unreadable docs dropped; foreign conversation IDs start a new conversation | `test_conversation_ids_are_not_shareable` |
| T9 | Leak via citations / existence oracle | Citations only from sealed passages; identical refusal text and 404 for missing vs forbidden | `test_chat_is_role_aware`, eval restricted/cross_department |
| T10 | Leak via logs / observability | Logs and audit carry IDs, counts, query hashes — never text | `test_model_never_sees_unauthorized_text` (checks logs), eval log leak check |
| T11 | Indirect prompt injection in documents | Detection at ingest (flags shown to admins); instruction-like sentences removed before the model; passages fenced as data; model has no tools | `test_injection_text_is_stripped_before_model`, `test_injection_detection_has_no_false_positive_on_policy_prose`, eval I01–I04 |
| T12 | Hostile upload (type confusion, oversize, parser crash) | Extension allow-list, 10 MB cap, parse errors fail the document only, files stored under random directories | `test_upload_rejects_bad_types`, `test_parser_rejects_unsupported_and_corrupt_files` |
| T13 | Admin abuse / self-escalation / repudiation | Role-gated endpoints; only knowledge_admin changes roles/department; no self-modification; denied attempts audited, before/after detail on ACL and user changes | `test_admin_endpoints_require_roles`, `test_it_admin_cannot_escalate_privileges`, audit assertions in `test_upload_index_answer_delete` |
| T14 | Diagnostics reveal restricted titles | Titles/sections redacted unless the admin can read them; no text | `test_diagnostics_redacts_titles_the_admin_cannot_read` |
| T15 | Stale or future policy presented as current | Currency rule in SQL and Python; superseded/future versions never retrieved | `test_current_version_selection`, `test_outdated_version_is_not_used`, eval O01–O04 |
| T16 | XSS from document text | SPA renders text only (no `dangerouslySetInnerHTML`); nginx CSP, `X-Frame-Options`, `nosniff` | code review of `frontend/src`, `frontend/nginx.conf` |

## Residual risks

- Injection detection is heuristic. Paraphrased attacks can pass it; the mitigation that
  matters is that the model sees only authorized text and has no tools, so a successful
  injection can at worst distort an answer built from documents the user may already read.
- An LLM answer can still be wrong while citing real passages; the verification agent removes
  sentences with low lexical support, which catches fabrication but not subtle misreading.
- Knowledge administrators see titles and ACLs of restricted documents (needed to manage them).
- Demo signing key and database passwords in `docker-compose.yml` are for local use only.
- Rate limiting, request size limits beyond uploads, and secret management are deployment concerns.
