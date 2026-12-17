#!/bin/sh
# Ensures the restricted runtime roles exist (ADR-0005). Runs as the `db-init` compose service on every
# `docker compose up`, before migrations, so it works for new and already-existing database volumes.
#
# - qbank_app:    used by the API.
# - qbank_ingest: used by the sandboxed document worker (ADR-0024). NOT a member of qbank_app: it can run the
#                 job functions and touch only the upload tables its own migration grants it.
# - qbank_worker: used by the background worker. A member of qbank_app (same tenant-restricted table
#                 access) plus, granted by migrations, the cross-coaching jobs_* functions the API
#                 must not have.
# Both can log in but own nothing, are not superusers and cannot bypass row-level security;
# migrations grant exactly the privileges they need. Passwords follow APP_DB_PASSWORD and
# WORKER_DB_PASSWORD in .env. In the cloud these roles are created once by infrastructure code instead.
#
# Connection comes from the standard PG* environment variables (PGHOST, PGUSER, PGPASSWORD, PGDATABASE).
set -eu
psql -v ON_ERROR_STOP=1 \
    -v app_password="$APP_DB_PASSWORD" -v worker_password="$WORKER_DB_PASSWORD" \
    -v ingest_password="$INGEST_DB_PASSWORD" <<'SQL'
-- A role is created with all its restrictions. An existing one only gets its password refreshed: a
-- managed database (RDS) admin is not a superuser, and PostgreSQL then refuses even
-- "ALTER ROLE ... NOSUPERUSER / NOBYPASSRLS". The next statement checks the restrictions held.
SELECT format(
    CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r.name)
        THEN 'ALTER ROLE %I LOGIN PASSWORD %L'
        ELSE 'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE'
    END,
    r.name, r.password)
FROM (VALUES ('qbank_app', :'app_password'), ('qbank_worker', :'worker_password'),
             ('qbank_ingest', :'ingest_password'))
    AS r (name, password)
\gexec
-- Superusers may also tighten an existing role, so an old role that was loosened is put right.
SELECT format('ALTER ROLE %I NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE', rolname)
FROM pg_roles
WHERE rolname IN ('qbank_app', 'qbank_worker', 'qbank_ingest')
  AND (SELECT rolsuper FROM pg_roles WHERE rolname = current_user)
\gexec
DO $check$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles
               WHERE rolname IN ('qbank_app', 'qbank_worker', 'qbank_ingest')
                 AND (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole)) THEN
        RAISE EXCEPTION 'a runtime role has elevated attributes; it must be fixed by a superuser';
    END IF;
END
$check$;
SELECT 'GRANT qbank_app TO qbank_worker'
WHERE NOT pg_has_role('qbank_worker', 'qbank_app', 'MEMBER')
\gexec
SQL
echo "qbank_app, qbank_worker and qbank_ingest roles ready"
