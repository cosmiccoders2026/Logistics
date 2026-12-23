-- TransPorter Pro — Least-Privilege PostgreSQL Role Provisioning
--
-- Usage (run as a PostgreSQL superuser or RDS/Cloud SQL admin):
--   psql -v ON_ERROR_STOP=1 \
--        -v db_name='transporter_pro' \
--        -v migrator_password="$MIGRATOR_DB_PASSWORD" \
--        -v app_password="$APP_DB_PASSWORD" \
--        -v readonly_password="$READONLY_DB_PASSWORD" \
--        -f infrastructure/database/init_roles.sql
--
-- IMPORTANT:
--   - Supply strong, unique passwords via psql variables / secret manager.
--   - Never commit real passwords or run the FastAPI application as postgres/migrator.
--   - Execute AFTER creating the target database.

\set ON_ERROR_STOP on

-- 1. Schema migration role (DDL owner, used strictly by CI/CD Alembic jobs)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'transporter_migrator') THEN
        CREATE ROLE transporter_migrator
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS;
    END IF;
END
$$;
ALTER ROLE transporter_migrator WITH PASSWORD :'migrator_password';

-- 2. Application runtime role (DML only — no DDL, no superuser, no bypass RLS)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'transporter_app') THEN
        CREATE ROLE transporter_app
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS
            CONNECTION LIMIT 50;
    END IF;
END
$$;
ALTER ROLE transporter_app WITH PASSWORD :'app_password';

-- 3. Read-only reporting / backup role (SELECT only)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'transporter_readonly') THEN
        CREATE ROLE transporter_readonly
            LOGIN
            NOSUPERUSER
            NOCREATEDB
            NOCREATEROLE
            NOREPLICATION
            NOBYPASSRLS
            CONNECTION LIMIT 10;
    END IF;
END
$$;
ALTER ROLE transporter_readonly WITH PASSWORD :'readonly_password';

-- Lock down default PUBLIC schema privileges
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE :"db_name" FROM PUBLIC;

-- Database-level CONNECT grants
GRANT CONNECT, TEMPORARY ON DATABASE :"db_name" TO transporter_migrator;
GRANT CONNECT ON DATABASE :"db_name" TO transporter_app;
GRANT CONNECT ON DATABASE :"db_name" TO transporter_readonly;

-- Schema-level privileges
GRANT USAGE, CREATE ON SCHEMA public TO transporter_migrator;
GRANT USAGE ON SCHEMA public TO transporter_app;
GRANT USAGE ON SCHEMA public TO transporter_readonly;

-- Existing tables & sequences
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO transporter_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO transporter_app;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO transporter_readonly;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO transporter_readonly;

-- Default privileges for future tables created by transporter_migrator
ALTER DEFAULT PRIVILEGES FOR ROLE transporter_migrator IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO transporter_app;
ALTER DEFAULT PRIVILEGES FOR ROLE transporter_migrator IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO transporter_app;

ALTER DEFAULT PRIVILEGES FOR ROLE transporter_migrator IN SCHEMA public
    GRANT SELECT ON TABLES TO transporter_readonly;
ALTER DEFAULT PRIVILEGES FOR ROLE transporter_migrator IN SCHEMA public
    GRANT SELECT ON SEQUENCES TO transporter_readonly;

-- Enforce safe session defaults
ALTER ROLE transporter_app SET timezone TO 'UTC';
ALTER ROLE transporter_app SET statement_timeout TO '30000';
ALTER ROLE transporter_app SET lock_timeout TO '10000';
ALTER ROLE transporter_app SET idle_in_transaction_session_timeout TO '60000';

ALTER ROLE transporter_readonly SET timezone TO 'UTC';
ALTER ROLE transporter_readonly SET statement_timeout TO '60000';
ALTER ROLE transporter_readonly SET default_transaction_read_only TO on;
