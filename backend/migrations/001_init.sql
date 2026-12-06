-- 001: core schema. Applied by `python -m knowledge_agent.cli migrate`.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS tenants (
  id   text PRIMARY KEY,
  name text NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
  tenant_id    text NOT NULL REFERENCES tenants(id),
  id           text NOT NULL,
  username     text NOT NULL,
  display_name text NOT NULL,
  department   text NOT NULL,
  roles        text[] NOT NULL DEFAULT '{}',
  title        text NOT NULL DEFAULT '',
  active       boolean NOT NULL DEFAULT true,
  acl_version  integer NOT NULL DEFAULT 1,
  PRIMARY KEY (tenant_id, id),
  UNIQUE (tenant_id, username)
);

CREATE TABLE IF NOT EXISTS documents (
  id                  text PRIMARY KEY,
  tenant_id           text NOT NULL REFERENCES tenants(id),
  doc_key             text NOT NULL,
  title               text NOT NULL,
  version             integer NOT NULL,
  department          text NOT NULL,
  visibility          text NOT NULL CHECK (visibility IN ('tenant', 'department', 'restricted')),
  allowed_departments text[] NOT NULL DEFAULT '{}',
  allowed_roles       text[] NOT NULL DEFAULT '{}',
  effective_date      date NOT NULL,
  status              text NOT NULL CHECK (status IN ('indexing', 'ready', 'failed', 'deleted')),
  source_path         text NOT NULL DEFAULT '',
  media_type          text NOT NULL DEFAULT '',
  chunk_count         integer NOT NULL DEFAULT 0,
  injection_flags     text[] NOT NULL DEFAULT '{}',
  error               text,
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, doc_key, version)
);
CREATE INDEX IF NOT EXISTS documents_tenant_key ON documents (tenant_id, doc_key, version DESC);

CREATE TABLE IF NOT EXISTS chunks (
  id          text PRIMARY KEY,
  tenant_id   text NOT NULL REFERENCES tenants(id),
  document_id text NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  ordinal     integer NOT NULL,
  section     text NOT NULL DEFAULT '',
  page        integer,
  text        text NOT NULL,
  -- Dimension-less column so the embedding model is configurable. For large corpora add an
  -- HNSW index on a fixed-dimension cast, e.g. ((embedding::vector(384)) vector_cosine_ops).
  embedding   vector NOT NULL,
  tsv         tsvector GENERATED ALWAYS AS (to_tsvector('english', section || ' ' || text)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_document ON chunks (document_id);
CREATE INDEX IF NOT EXISTS chunks_tsv ON chunks USING gin (tsv);

CREATE TABLE IF NOT EXISTS audit_log (
  id        bigserial PRIMARY KEY,
  tenant_id text NOT NULL,
  actor_id  text NOT NULL,
  action    text NOT NULL,
  target    text NOT NULL DEFAULT '',
  outcome   text NOT NULL DEFAULT 'ok',
  detail    jsonb NOT NULL DEFAULT '{}',
  at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS audit_tenant_at ON audit_log (tenant_id, at DESC);

CREATE TABLE IF NOT EXISTS kb_revisions (
  tenant_id text PRIMARY KEY,
  revision  bigint NOT NULL DEFAULT 0
);

-- Tenant isolation, defence in depth: every query runs with app.tenant_id set, and row-level
-- security hides other tenants' rows even if application SQL forgot a tenant predicate.
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE users FORCE ROW LEVEL SECURITY;
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents FORCE ROW LEVEL SECURITY;
ALTER TABLE chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks FORCE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tenant_isolation ON users;
CREATE POLICY tenant_isolation ON users USING (tenant_id = current_setting('app.tenant_id', true) OR current_setting('app.tenant_id', true) = '*');
DROP POLICY IF EXISTS tenant_isolation ON documents;
CREATE POLICY tenant_isolation ON documents USING (tenant_id = current_setting('app.tenant_id', true));
DROP POLICY IF EXISTS tenant_isolation ON chunks;
CREATE POLICY tenant_isolation ON chunks USING (tenant_id = current_setting('app.tenant_id', true));
DROP POLICY IF EXISTS tenant_isolation ON audit_log;
CREATE POLICY tenant_isolation ON audit_log USING (tenant_id = current_setting('app.tenant_id', true));
