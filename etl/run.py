"""Phase 5 batch entry point. Run with the project Python from WSL."""

import csv
import datetime as dt
import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "database"), str(ROOT)]
import load
import verify
import warehouse_load as warehouse

from warehouse import snapshot as ch

STATE = ROOT / ".runtime" / "phase5"
REPORTS = ROOT / "etl" / "reports"


def current(folder=STATE):
    marker = folder / "CURRENT"
    if not marker.exists():
        return None
    key = marker.read_text().strip()
    if len(key) != 32 or any(c not in "0123456789abcdef" for c in key):
        raise ValueError("Invalid published snapshot key")
    path = folder / key
    if not path.is_dir() or path.is_symlink():
        raise ValueError("Published directory unavailable")
    return path


def audit(event):
    record = json.dumps({"utc": dt.datetime.now(dt.UTC).isoformat(), **event})
    with (REPORTS / "runs.jsonl").open("a", encoding="utf-8") as log:
        log.write(record + "\n")
    print(record, flush=True)


def publish(db, folder, run_id, validator=ch.reconcile):
    active = current(folder)
    with db.transaction():
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute("SET LOCAL DateStyle='ISO,YMD'")
        batches = warehouse.delta(db, active)
        if not batches and active:
            return active, {}
        with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="stress-stage-") as tmp:
            candidate = Path(tmp) / "store"
            candidate.mkdir()
            written = warehouse.project(db, candidate, active, batches)
            # Compare the candidate against the same source snapshot, with the
            # independent Phase 4 verifier on a separate read-only connection.
            snapshot = db.execute("SELECT pg_export_snapshot()").fetchone()[0]
            with load.connect() as check_db, check_db.transaction():
                check_db.execute(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
                )
                from psycopg import sql

                check_db.execute(
                    sql.SQL("SET TRANSACTION SNAPSHOT {}").format(sql.Literal(snapshot))
                )
                validator(check_db, candidate, False)
            # DrvFS cannot provide the POSIX timestamps needed by MergeTree
            # during writes. Close the in-memory build and check its copy on D.
            final = folder / run_id
            final.mkdir()
            warehouse.copy_snapshot(candidate, final)
            with load.connect() as persisted:
                validator(persisted, final, False)
            pointer = folder / ("next-" + run_id)
            pointer.write_text(run_id + "\n", encoding="ascii")
            pointer.replace(folder / "CURRENT")
    return final, written


def run():
    os.umask(0o077)
    STATE.mkdir(exist_ok=True, parents=True)
    REPORTS.mkdir(exist_ok=True)
    run_id = uuid.uuid4().hex
    log = {"run": run_id}
    stage = "validate_inputs"
    try:
        audit({**log, "status": "running", "stage": stage})
        # Phase 3 reads the approved native releases, validates the reviewed
        # field register and applies the Phase 2 selection and response rules.
        inputs = load.approved()
        with load.connect() as db:
            stage = "acquire_writer"
            if not db.execute(
                "SELECT pg_try_advisory_lock(hashtext('stress_dw_etl'))"
            ).fetchone()[0]:
                raise RuntimeError("Another load is active")
            stage = "load_postgresql"
            log["new_ledger_rows"] = load.load(db, inputs)
            stage = "reconcile_source"
            verify.compare(db, inputs)
            stage = "stage_and_publish"
            initial = current(STATE) is None
            target, written = publish(db, STATE, run_id)
            # Container dashboard receives only the version marker, never warehouse rows.
            if marker_dir := os.environ.get("STRESS_DASHBOARD_MARKER_DIR"):
                public = Path(marker_dir)
                public.mkdir(parents=True, exist_ok=True)
                next_marker = public / ("next-" + run_id)
                next_marker.write_text(target.name + "\n", encoding="ascii")
                next_marker.replace(public / "CURRENT")
            log.update(
                {
                    "published": target.name,
                    "inserted": written,
                    "mode": "unchanged"
                    if not written
                    else "snapshot"
                    if initial
                    else "incremental",
                }
            )
            stage = "reopen_and_verify"
            with load.connect() as fresh:
                totals, checks = ch.reconcile(fresh, target, False)
        for name, header, rows in [
            ("coverage", ch.HEADER, totals),
            ("checks", ["test", "count", "result"], checks),
        ]:
            with (REPORTS / (name + ".csv")).open(
                "w", encoding="utf8", newline=""
            ) as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows(rows)
        log.update(
            {
                "checks": len(checks),
                "submissions": sum(r[5] for r in totals),
                "cells": sum(r[7] for r in totals),
                "valid": sum(r[8] for r in totals),
            }
        )
        audit({**log, "status": "success", "stage": "complete"})
    except Exception as exc:
        # CSV content and database diagnostics may contain private survey responses.
        audit(
            {
                **log,
                "status": "failed",
                "stage": stage,
                "exception": type(exc).__name__,
                "sqlstate": getattr(exc, "sqlstate", None),
            }
        )
        if __name__ == "__main__":
            sys.exit(1)
        raise


if __name__ == "__main__":
    run()
