# Architecture

## Goals

1. Answer questions about policies, HR processes, SOPs and project documents with citations.
2. Use only content the authenticated user may read. Enforce this in deterministic code, never in a prompt.
3. Make every step observable without logging document text.

## Components

```mermaid
flowchart LR
  subgraph Browser
    UI[React + TypeScript + Tailwind SPA]
  end
  subgraph API[FastAPI backend]
    AUTH[Authenticator<br/>OIDC RS256 / demo HS256]
    ORCH[Orchestrator]
    ING[Ingestor<br/>parse → chunk → embed]
    GUARD[AccessGuard + ModelGateway]
    CACHE[(Permission-scoped<br/>response cache)]
    MEM[(Per-user<br/>conversation memory)]
  end
  subgraph Data[PostgreSQL 16 + pgvector]
    DOCS[(documents)]
    CHUNKS[(chunks<br/>vector + tsvector)]
    USERS[(users / tenants)]
    AUDIT[(audit_log)]
  end
  LLM[[Answer model<br/>extractive · Google ADK LlmAgent<br/>Gemini or LiteLLM/Ollama]]

  UI -- Bearer token --> AUTH --> ORCH
  ORCH --> GUARD --> LLM
  ORCH <--> CACHE
  ORCH <--> MEM
  ORCH -- "SQL with ACL predicate + RLS" --> CHUNKS
  ING --> DOCS & CHUNKS
  ORCH --> AUDIT
```

The store has two implementations with one contract (`store/base.py`): `PostgresStore`
(production, Docker Compose) and `MemoryStore` (tests and the zero-dependency demo).
`tests/test_postgres.py` checks that the SQL authorization predicate returns exactly the
documents the Python policy allows, for every seeded user.

## Agent workflow (one chat turn)

```mermaid
sequenceDiagram
  participant U as User
  participant P as Profile Agent
  participant C as Coordinator Agent
  participant R as Knowledge Retrieval Agent
  participant G as AccessGuard / ModelGateway
  participant A as Answer Generation Agent (model)
  participant V as Verification Agent
  U->>P: message + verified identity (tenant, subject)
  P->>P: load user record (roles, department, active, acl_version)
  P->>C: Principal
  C->>C: intent (policy / profile / smalltalk), follow-up expansion,<br/>flag permission claims as ignored
  C->>R: query
  R->>R: semantic + keyword search with ACL inside the query,<br/>RRF fusion, coverage rerank
  R->>G: candidate chunks
  G->>G: re-check each chunk against fresh metadata,<br/>strip injected instructions, seal context for this principal
  G->>A: sealed passages only (fails closed on mismatch)
  A->>V: draft sentences with [n] references
  V->>V: drop unsupported sentences, validate citations,<br/>detect conflicting values, note injection sources
  V->>U: answer, citations, warnings, conflicts, timeline
```

| Agent | Kind | Responsibility |
|---|---|---|
| Coordinator | deterministic | Routes intent, expands follow-ups from the user's own memory, ignores permission claims in text |
| Profile | deterministic | Loads the authoritative profile from the user store |
| Knowledge Retrieval | deterministic | Hybrid search restricted to readable, current document versions |
| Answer Generation | model | Writes the answer from sealed passages. `extractive` (offline) or Google ADK `LlmAgent` |
| Verification | deterministic | Support check per sentence, citation validity, conflict and injection reporting |

Only the Answer Generation agent uses a language model. It receives passages and the question,
has no tools, and runs in a fresh ADK session per request, so the model cannot widen access.

## Authorization model

| Visibility | Readable by (same tenant, document `ready`) |
|---|---|
| `tenant` | every active user |
| `department` | users whose department is in `allowed_departments`, **or** whose role is in `allowed_roles` |
| `restricted` | users with a role in `allowed_roles` **and** (no departments listed **or** department listed) |

Only the **current version** of a policy is retrievable: the newest `ready` version whose
`effective_date` is not in the future. Older versions stay for audit; future versions wait.

Enforcement points, in order:

1. `store.vector_search` / `store.keyword_search`: the ACL and currency predicate is part of
   the SQL (`security/access.py: SQL_READ_PREDICATE`), so unauthorized rows are never ranked.
   BM25 statistics in the memory store are computed from readable chunks only.
2. PostgreSQL row-level security on `app.tenant_id` isolates tenants under the application SQL.
   The API connects as the `knowledge_app` NOSUPERUSER role so RLS applies.
3. `AccessGuard.seal()` re-checks every chunk against fresh metadata (defence against a buggy
   or stale search layer; tested with a deliberately leaky store).
4. `ModelGateway.complete()` re-verifies the sealed context for the same principal immediately
   before the model call and fails closed (`409`) if anything changed.
5. Cache keys contain the access fingerprint (tenant, roles, department, `acl_version`) and the
   knowledge-base revision; hits are re-validated. Memory turns citing now-unreadable documents
   are dropped. Conversation IDs are bound to their owner.

## Ingestion

`parse` (PDF via pypdf, DOCX via python-docx, TXT, Markdown) → sections with heading and page →
`chunk` (`section` structure-aware, `fixed`, or `sliding` with overlap; configurable size) →
injection scan → `embed` (offline hashing embedder or any OpenAI-compatible `/v1/embeddings`
endpoint) → `replace_chunks`. Document-control lines (`Owner:`, `Version:`, `Effective date:`)
become metadata. Every write bumps the tenant's knowledge-base revision, which invalidates
cached answers. Delete removes chunks and embeddings and keeps a tombstone row for audit.

## Retrieval

- **Semantic:** cosine similarity over embeddings (pgvector `<=>`).
- **Keyword:** PostgreSQL full-text (`ts_rank_cd`) or in-memory BM25.
- **Hybrid:** reciprocal-rank fusion (k = 60) of both lists.
- **Rerank:** 0.7 × query-term coverage + 0.3 × normalised first-stage score. Coverage is also
  the evidence gate: below `KA_MIN_EVIDENCE_SCORE` (0.6) the system refuses.

## Configuration

All settings are environment variables with prefix `KA_` (`knowledge_agent/config.py`), for
example `KA_STORE`, `KA_RETRIEVAL_MODE`, `KA_CHUNK_STRATEGY`, `KA_LLM_PROVIDER`, `KA_LLM_MODEL`,
`KA_EMBEDDING_PROVIDER`. See `.env.example`.
