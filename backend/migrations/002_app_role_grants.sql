-- 002: least-privilege runtime role. Superusers bypass row-level security, so the API must
-- connect as a NOSUPERUSER role. The role itself is created by deploy/postgres/init.sql
-- (or by your DBA); this migration only grants table privileges when it exists.
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'knowledge_app') THEN
    GRANT USAGE ON SCHEMA public TO knowledge_app;
    GRANT SELECT, INSERT, UPDATE, DELETE ON tenants, users, documents, chunks, audit_log, kb_revisions TO knowledge_app;
    GRANT USAGE, SELECT ON SEQUENCE audit_log_id_seq TO knowledge_app;
  END IF;
END $$;
