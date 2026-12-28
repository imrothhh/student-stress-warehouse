"""Small operator commands executed in the ETL environment, never in the DAG parser."""

import argparse
import csv
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT / "etl"), str(PROJECT)]
import run
import test_replay

from run import ch, load


def preflight():
    inventory, _, files = load.review.load_inputs()
    ch.check(
        ch.BINARY.is_file() and os.access(ch.BINARY, os.X_OK), "ClickHouse unavailable"
    )
    with load.connect() as db:
        database, pending = db.execute(
            "SELECT current_database(),sum(pending) FROM survey.coverage"
        ).fetchone()
        ch.check(
            database == "stress_oltp" and pending == 0,
            "Unexpected operational database",
        )
    print(
        f"Verified {files} pinned files for {len(inventory)} releases. PostgreSQL ready. Pending: 0."
    )


def invalid_copy():
    # Use a tiny fixture and the actual Phase 2 integrity guard. Neither the
    # manifest nor any response file in the approved workspace is modified.
    review = load.review
    previous = review.ROOT
    with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="stress-hash-") as tmp:
        root = Path(tmp)
        (root / "profiling").mkdir()
        directory = root / "raw" / "original"
        directory.mkdir(parents=True)
        original = next((previous / "raw" / "original").glob("*.csv"))
        shutil.copyfile(original, directory / original.name)
        with (directory / original.name).open("ab") as stream:
            stream.write(b"\n")
        with (root / "profiling" / "manifest.csv").open("w", newline="") as stream:
            entries = load.review.read_csv("manifest.csv")
            writer = csv.DictWriter(stream, fieldnames=entries[0].keys())
            writer.writeheader()
            writer.writerows(
                r for r in entries if r["Local path"] == "raw/original/" + original.name
            )
        try:
            review.ROOT = root
            review.load_inputs()
        except ValueError as error:
            if str(error).startswith("Release changed:"):
                print(
                    "DRILL: source SHA-256 mismatch rejected in isolated memory.",
                    flush=True,
                )
                sys.exit(42)
            raise
        finally:
            review.ROOT = previous
    raise RuntimeError("Drill did not reject changed input")


def verify():
    path = run.current()
    ch.check(path is not None, "Missing publication")
    with load.connect() as db:
        totals, checks = ch.reconcile(db, path, False)
    ch.check(run.current() == path, "Publication changed during verification")
    ch.check(len(checks) == 27 and all(r[2] == "pass" for r in checks), "Quality gate")
    with (run.REPORTS / "coverage.csv").open(encoding="utf-8-sig") as stream:
        report = list(csv.reader(stream))
    ch.check(
        report == [list(ch.HEADER)] + [list(map(str, r)) for r in totals],
        "Aggregate coverage report differs",
    )
    print(
        json.dumps(
            {
                "verified": len(checks),
                "submissions": sum(r[5] for r in totals),
                "cells": sum(r[7] for r in totals),
                "valid": sum(r[8] for r in totals),
            }
        )
    )


def replay():
    # The test recreates both historical batch groups in its own workspace.
    before = run.current()
    with (
        tempfile.TemporaryDirectory(dir=run.STATE, prefix="airflow-replay-") as tmp,
        load.connect() as db,
    ):
        db.execute("SET default_transaction_read_only=on")
        result = test_replay.exercise(Path(tmp), db)
    ch.check(run.current() == before, "Active version changed during the test")
    ch.check(
        result["retry_inserts"] == 0
        and result["kept_prior_version_on_failure"]
        and result["reconciled_checks"] == 27
        and result["answer_cells"] == 81416,
        "Incremental test failed",
    )
    print("Replay complete. Published production version stayed unchanged.")


if __name__ == "__main__":
    os.umask(0o077)
    operations = {
        "preflight": preflight,
        "invalid_copy": invalid_copy,
        "verify": verify,
        "replay": replay,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=operations)
    action = parser.parse_args().command
    try:
        operations[action]()
    except Exception as error:
        print(
            f"{action} failed: {type(error).__name__}. No response data logged.",
            flush=True,
        )
        sys.exit(1)
