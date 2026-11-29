-- Create dedicated non-superuser role for FastAPI application so PostgreSQL RLS is strictly enforced.
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'lingua_app') THEN
    CREATE ROLE lingua_app LOGIN PASSWORD 'lingua_app_dev_pw' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
  END IF;
END
$$;

GRANT CONNECT ON DATABASE linguaos TO lingua_app;
GRANT USAGE ON SCHEMA public TO lingua_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lingua_admin IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE, USAGE ON TABLES TO lingua_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lingua_admin IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO lingua_app;
