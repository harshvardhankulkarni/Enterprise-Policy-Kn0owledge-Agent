# Enterprise Policy Knowledge Agent

A permission-aware, multi-agent RAG assistant that answers questions about company policies,
HR processes, standard operating procedures and project documentation — with citations, and
only from documents the signed-in user is allowed to read.

Independently developed open-source showcase. All companies, people and documents are fictional.

![Chat with citations, conflict detection and the agent timeline](docs/screenshots/02-chat-conflict-timeline.png)

## What it demonstrates

- **Authorization in code, not prompts.** Access rules run inside the SQL that ranks chunks,
  PostgreSQL row-level security isolates tenants, and a sealed-context gateway re-checks every
  passage immediately before the model call. Tests prove unauthorized text never reaches the model.
- **Five agents:** Coordinator, Profile, Knowledge Retrieval, Answer Generation (Google ADK
  `LlmAgent` or an offline extractive model) and Verification (support, citations, conflicts).
- **Enterprise knowledge management:** PDF/DOCX/TXT/Markdown ingestion, configurable chunking,
  hybrid retrieval (pgvector + full-text, RRF, rerank), versions and effective dates,
  department/role/document ACLs, tenants, deletion, re-indexing, revocation and audit history.
- **Defences** against leaks through vector search, cache, citations, memory and logs, and
  against indirect prompt injection in uploaded documents.
- **Evaluation:** 60 labeled scenarios; retrieval, groundedness, citation, refusal and
  access-control metrics; semantic vs keyword vs hybrid comparison.

## Quick start

```sh
cp .env.example .env
docker compose up --build
```

Open http://localhost:8080 and pick a demo identity. The API is on http://localhost:8000
(`/api/health`, OpenAPI at `/docs`).

Without Docker (in-memory store; Python 3.11+, Node 20+):

```sh
python -m venv .venv
.venv/bin/pip install -e "backend[dev]"            # Windows: .venv\Scripts\pip install -e "backend[dev]"
cd backend && ../.venv/bin/uvicorn knowledge_agent.main:app_factory --factory --port 8000
cd frontend && npm install && npm run dev            # http://localhost:5173
```

Use a real model (optional):

```sh
.venv/bin/pip install -e "backend[adk]"
export KA_LLM_PROVIDER=adk KA_LLM_MODEL=gemini-2.5-flash GOOGLE_API_KEY=...        # Gemini
export KA_LLM_PROVIDER=adk KA_LLM_MODEL=ollama_chat/llama3.1 OLLAMA_API_BASE=http://localhost:11434   # local
```

## Test and evaluate

```sh
cd backend
python -m pytest                          # 53 tests; Postgres tests use pgserver or KA_TEST_DATABASE_URL
python -m knowledge_agent.evaluation      # writes reports/benchmark.{json,md}
cd ../frontend && npm run build
```

Current offline benchmark ([full report](reports/benchmark.md)):

| Metric | Result |
|---|---|
| Scenarios passed | 59 / 60 |
| Access-control checks | 61 / 61 (model input, answers, citations, logs) |
| Retrieval recall@5 (hybrid) | 100 % |
| Groundedness | 100 % |
| Citation accuracy | 98.6 % |
| Refusal correctness | 98.3 % |

These numbers come from the deterministic offline configuration on a small synthetic corpus;
read [docs/evaluation.md](docs/evaluation.md) before comparing them with anything.

## Repository layout

```
backend/
  knowledge_agent/
    agents/        coordinator, profile, retrieval, answer, verification; guard, cache, memory
    ingest/        parsers (pdf/docx/txt/md), chunking strategies, pipeline
    retrieval/     embeddings, semantic/keyword/hybrid search, rerank
    security/      access policy (Python + SQL), auth (OIDC/demo), injection defence
    store/         PostgreSQL + pgvector store, in-memory store
    main.py        FastAPI app        evaluation.py   benchmark harness
  migrations/      SQL migrations (schema, RLS, least-privilege grants)
  tests/           pytest suite
frontend/          React + TypeScript + Tailwind SPA
data/              synthetic corpus (2 tenants, 18 documents) and seed users
eval/              labeled scenarios, access matrix, canaries
reports/           benchmark results
docs/              architecture, API, authentication, threat model, evaluation, demo, screenshots
scripts/           corpus generator for the DOCX/PDF/TXT fixtures
```

## Documentation

- [Architecture](docs/architecture.md) — components, agent workflow, enforcement points
- [API](docs/api.md)
- [Authentication](docs/authentication.md) — OIDC, demo identities, roles
- [Threat model](docs/threat-model.md) — threats, controls and the tests that prove them
- [Evaluation](docs/evaluation.md) — dataset, metric definitions, how to read the results
- [Demo script and limitations](docs/demo.md)

## Screenshots

| | |
|---|---|
| ![Login](docs/screenshots/01-login.png) | ![Refusal and source viewer](docs/screenshots/03-refusal-and-source-viewer.png) |
| ![Knowledge base admin](docs/screenshots/04-knowledge-base-admin.png) | ![Retrieval diagnostics](docs/screenshots/05-retrieval-diagnostics.png) |
| ![Evaluation dashboard](docs/screenshots/06-evaluation-dashboard.png) | |

## License

MIT. See [LICENSE](LICENSE).
