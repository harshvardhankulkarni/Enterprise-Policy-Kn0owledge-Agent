-- Runs once when the Postgres container initialises an empty data directory.
-- Least-privilege runtime role: NOSUPERUSER so row-level security applies to the API.
-- Demo password only; set your own via a secret manager outside local demos.
CREATE ROLE knowledge_app LOGIN PASSWORD 'knowledge_app' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE EXTENSION IF NOT EXISTS vector;
