#!/bin/bash
# Run from WSL as root. Only initializes a new, dedicated database.
set -euo pipefail
cd "$(dirname "$0")/.."
export PGCLIENTENCODING=UTF8
db=stress_oltp
psql_admin() { runuser -u postgres -- psql -X -q -v ON_ERROR_STOP=1 "$@"; }
if [[ "$(psql_admin -d postgres -Atc "SELECT count(*) FROM pg_database WHERE datname='stress_oltp'")" != 0 ]]; then
    echo "stress_oltp already exists. Use load.py to resume an installed catalog." >&2
    exit 1
fi
# Generate the catalog before making database changes. Raw responses never enter this stream.
seed=$(mktemp)
trap 'rm -f "$seed"' EXIT
runuser -u airflow -- "$PWD/.runtime/stress-p3/bin/python" database/load.py --catalog > "$seed"
psql_admin -d postgres <<'SQL'
BEGIN;
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='stress_ingest') THEN
        CREATE ROLE stress_ingest NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='stress_reader') THEN
        CREATE ROLE stress_reader NOLOGIN;
    END IF;
    IF EXISTS (SELECT FROM pg_roles WHERE rolname IN ('stress_reader','stress_ingest')
               AND (rolcanlogin OR rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls)) THEN
        RAISE EXCEPTION 'Project role name conflicts with another account';
    END IF;
END $$;
COMMIT;
CREATE DATABASE stress_oltp TEMPLATE template0 ENCODING 'UTF8';
REVOKE ALL ON DATABASE stress_oltp FROM PUBLIC;
GRANT CONNECT ON DATABASE stress_oltp TO stress_ingest, stress_reader;
SQL
{
    cat database/schema.sql
    cat "$seed"
    echo 'GRANT stress_ingest TO airflow;'
} | psql_admin -d "$db" --single-transaction -f -
psql_admin -d "$db" -c 'SELECT release_id,input_rows FROM survey.coverage ORDER BY 1'
