"""Initialize only dedicated Compose databases; never connect to the WSL database."""
import os
import sys
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "database"), str(ROOT)]
import load

def initialize():
    # Validate native inputs and derive the trusted catalog before creating objects.
    catalog = load.catalog(*load.approved())
    with psycopg.connect(os.environ["STRESS_ADMIN_DSN"], autocommit=True) as admin:
        if admin.info.host != "postgres" or admin.info.dbname != "postgres":
            raise ValueError("Refusing an unexpected database host")
        for name in ("stress_ingest", "stress_reader"):
            if not admin.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (name,)).fetchone():
                admin.execute(sql.SQL("CREATE ROLE {} NOLOGIN").format(sql.Identifier(name)))
        for name, secret in (("stress_loader", "STRESS_DB_PASSWORD"), ("airflow_meta", "AIRFLOW_DB_PASSWORD")):
            if not admin.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (name,)).fetchone():
                admin.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(name), sql.Literal(os.environ[secret])))
        admin.execute("GRANT stress_ingest TO stress_loader")
        for name, owner in (("stress_oltp", "postgres"), ("airflow_meta", "airflow_meta")):
            if not admin.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
                admin.execute(sql.SQL("CREATE DATABASE {} OWNER {} TEMPLATE template0 ENCODING 'UTF8'").format(
                    sql.Identifier(name), sql.Identifier(owner)))
        admin.execute("REVOKE ALL ON DATABASE stress_oltp FROM PUBLIC")
        admin.execute("GRANT CONNECT ON DATABASE stress_oltp TO stress_ingest, stress_reader")
    with psycopg.connect(os.environ["STRESS_ADMIN_DSN"], dbname="stress_oltp") as db:
        with db.transaction():
            db.execute("SELECT pg_advisory_xact_lock(hashtext('stress_compose_bootstrap'))")
            if db.execute("SELECT to_regnamespace('survey')").fetchone()[0] is None:
                db.execute((ROOT / "database/schema.sql").read_text(encoding="utf-8-sig"))
                for table, rows in catalog.items():
                    with db.cursor().copy(sql.SQL("COPY survey.{} FROM STDIN").format(sql.Identifier(table))) as sink:
                        for row in rows:
                            sink.write_row(row)
                # Fresh imports omit the 603 stage-only rows under the approved rule.
                # No migration deletes records in this new database.
                db.execute("""ALTER TABLE survey.survey_response
                    DROP CONSTRAINT survey_response_decision_check,
                    ADD CONSTRAINT survey_response_decision_check
                    CHECK (decision IN ('eligible','excluded'))""")
    # Existing catalog validation is also performed by the idempotent loader.
    home = Path("/opt/airflow")
    home.mkdir(exist_ok=True)
    password = home / "admin-passwords.json"
    if not password.exists():
        password.write_text('{"admin": "admin"}\n')
        password.chmod(0o600)
    print("Compose databases and catalog ready; original WSL services unchanged.")

if __name__ == "__main__":
    try:
        initialize()
    except Exception as error:
        print(f"Bootstrap failed: {type(error).__name__}. Inspect configuration privately.", file=sys.stderr)
        sys.exit(1)
