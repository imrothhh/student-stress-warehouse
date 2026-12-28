"""Replay real historical batches in an isolated test warehouse, without writing to PostgreSQL."""

import json
import tempfile
import uuid
from pathlib import Path

import run
from run import ch, load, warehouse


def reject(*_):
    raise ValueError("deliberate validation failure")


def exercise(folder, db):
    baseline = folder / uuid.uuid4().hex
    baseline.mkdir()
    with tempfile.TemporaryDirectory(
        dir="/dev/shm", prefix="stress-replay-"
    ) as sandbox:
        stage = Path(sandbox) / "data"
        stage.mkdir()
        with db.transaction():
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            history = warehouse.delta(db, None)
            initial = [r for r in history if r[3] == "prefix_replay"]
            replay_basis = "recorded-prefix-batches"
            if not initial:
                # A fresh full import has one committed batch per release. Replay
                # actual release batches without inventing IDs or editing OLTP history.
                initial = history[:1]
                replay_basis = "committed-release-batches"
            if not initial or len(initial) == len(history):
                raise ValueError("This test requires at least two committed historical batches.")
            first = warehouse.project(db, stage, None, initial)
            warehouse.copy_snapshot(stage, baseline)
    marker = folder / "CURRENT"
    marker.write_text(baseline.name)
    try:
        run.publish(db, folder, uuid.uuid4().hex, validator=reject)
    except ValueError as exc:
        if str(exc) != "deliberate validation failure":
            raise
    else:
        raise AssertionError("Failed candidate published")
    ch.check(run.current(folder) == baseline, "Pointer advanced on failed validation")
    active, written = run.publish(db, folder, uuid.uuid4().hex)
    ch.check(active != baseline, "Expected new published snapshot")
    again, repeated = run.publish(db, folder, uuid.uuid4().hex)
    ch.check(again == active and not repeated, "Unexpected replay changes")
    with load.connect() as fresh:
        totals, checks = ch.reconcile(fresh, again, False)
    result = {
        "replay_basis": replay_basis,
        "prefix": first,
        "increment": written,
        "retry_inserts": sum(repeated.values()),
        "kept_prior_version_on_failure": True,
        "reconciled_checks": len(checks),
        "answer_cells": sum(r[7] for r in totals),
    }
    print(json.dumps(result, indent=2), flush=True)
    return result


if __name__ == "__main__":
    with (
        tempfile.TemporaryDirectory(dir=run.STATE, prefix="test-") as work,
        load.connect() as connection,
    ):
        results = exercise(Path(work), connection)
    (run.REPORTS / "incremental.json").write_text(json.dumps(results, indent=2) + "\n")
