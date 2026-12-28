"""Build or independently check the fixed Phase 4 warehouse. Only aggregates leave WSL."""

import argparse
import csv
import json
import os
import subprocess
import tempfile
from pathlib import Path

import psycopg

HERE = Path(__file__).resolve().parent
HOME = HERE.parent / ".runtime" / "stress-ch"
BINARY = Path(os.environ.get("CLICKHOUSE_BINARY", str(HOME / "bin/clickhouse")))
WAREHOUSE = HOME / "warehouse"

# Explicit grains and field order match schema.sql. No PostgreSQL credential is sent to ClickHouse.
QUERIES = {
    "dim_release": """
        SELECT release_id,source_id,title,version,published::text,release_url,citation,
               license,sha256,evidence,input_rows
        FROM survey.survey_release JOIN survey.source USING (source_id)""",
    "dim_question": """
        SELECT release_id,position,instrument_key,i.title,meaning,heading,storage_hint,
               unit_or_scale,reverse_key::int,review_note
        FROM survey.question q JOIN survey.instrument i USING (release_id,instrument_key)
        WHERE disposition='answer'""",
    "dim_option": """
        SELECT release_id,position,label,native_rank
        FROM survey.response_option JOIN survey.question USING (release_id,position)
        WHERE disposition='answer'""",
    "fact_submission": """
        SELECT release_id,respondent_id::text,batch_id FROM survey.survey_response
        WHERE decision='eligible'""",
    "fact_answer": """
        SELECT a.release_id,s.respondent_id::text,a.position,a.status,a.native_value
        FROM survey.eligible_answers a JOIN survey.survey_response s USING(release_id,record_no)
        WHERE s.decision='eligible'""",
    "fact_import": """
        WITH retained AS (
            SELECT release_id,batch_id,count(*) AS n,
                   count(*) FILTER (WHERE decision='eligible') AS eligible,
                   count(*) FILTER (WHERE decision='excluded') AS excluded
            FROM survey.survey_response GROUP BY release_id,batch_id
        ), held AS (
            SELECT release_id,batch_id,count(*) AS metrics
            FROM survey.survey_response JOIN survey.answer USING (release_id,record_no)
              JOIN survey.question USING (release_id,position)
            WHERE disposition='supplied_metric' GROUP BY release_id,batch_id
        )
        SELECT release_id,batch_id,to_char(imported_at AT TIME ZONE 'UTC','YYYY-MM-DD HH24:MI:SS.US'),
               mode,through_record,coalesce(n,0),coalesce(eligible,0),coalesce(excluded,0),coalesce(metrics,0)
        FROM survey.import_batch LEFT JOIN retained USING (release_id,batch_id)
        LEFT JOIN held USING (release_id,batch_id)""",
}
BASELINE = """
    SELECT release_id,evidence,input_rows,received,input_rows-received,eligible,excluded,
           cells-held_metrics,cells-held_metrics-blanks-refusals,blanks,refusals,held_metrics
    FROM survey.coverage ORDER BY release_id
"""
HEADER = [
    "release_id",
    "degree_basis",
    "original_rows",
    "retained",
    "outside_ledger",
    "submissions",
    "excluded",
    "cells",
    "valid_answers",
    "blanks",
    "refusals",
    "held_cells",
]


def query(path, sql, payload=None):
    cmd = [
        str(BINARY),
        "local",
        "--path",
        str(path),
        "--max_threads",
        "2",
        "--max_memory_usage",
        "1073741824",
        "--output_format_json_quote_64bit_integers=0",
        "--format",
        "JSONCompactEachRow",
        "--query",
        sql,
    ]
    result = subprocess.run(cmd, check=False, input=payload, capture_output=True)
    if result.returncode:
        # A parser error may include a raw response. Display only the exception code.
        code = result.stderr.split(b".", 1)[0][:18]
        raise RuntimeError(f"ClickHouse failed ({code!r}) in {sql[:65]}")
    return [tuple(json.loads(line)) for line in result.stdout.splitlines() if line]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def reconcile(db, path, build):
    db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    db.execute("SET LOCAL DateStyle='ISO,YMD'")
    source = db.execute(BASELINE).fetchall()
    check(
        db.execute("SELECT sum(pending) FROM survey.coverage").fetchone()[0] == 0,
        "Pending decisions",
    )
    check(
        [(r[0], r[3], r[5], r[7]) for r in source]
        == [
            ("A_v2", 140, 100, 700),
            ("B_v1", 3000, 3000, 48000),
            ("C_v1", 300, 300, 9000),
            ("D_v2", 1000, 847, 23716),
            ("E_v2", 7, 0, 0),
            ("F_v1", 1100, 0, 0),
        ],
        "Unexpected operational coverage. Review this snapshot first.",
    )
    if build:
        query(path, (HERE / "schema.sql").read_text(encoding="utf-8-sig"))
    checks = []
    for name, statement in QUERIES.items():
        expected = db.execute(statement).fetchall()
        if build:
            stream = "".join(
                json.dumps(row, ensure_ascii=False) + "\n" for row in expected
            )
            query(
                path,
                f"INSERT INTO stress_dw.{name} FORMAT JSONCompactEachRow",
                stream.encode(),
            )
        actual = query(path, f"SELECT * FROM stress_dw.{name}")
        check(
            len(expected) == len(actual) and set(expected) == set(actual),
            name + " failed row comparison",
        )
        checks.append((name + " exact row comparison", len(actual), "pass"))
    failures = query(path, (HERE / "checks.sql").read_text(encoding="utf-8-sig"))
    for label, n in failures:
        check(n == 0, f"{label}: {n} violations")
        checks.append((label, n, "pass"))
    coverage = query(path, "SELECT * FROM stress_dw.v_coverage ORDER BY release_id")
    check(coverage == source, "Source coverage mismatch")
    denominators = db.execute("""
        SELECT release_id,position,meaning,count(*),count(*) FILTER (WHERE status='valid'),
               count(*) FILTER (WHERE status='blank'),count(*) FILTER (WHERE status='refused')
        FROM survey.eligible_answers GROUP BY 1,2,3 ORDER BY 1,2
    """).fetchall()
    warehouse = query(
        path,
        """SELECT release_id,position,meaning,submissions,valid_answers,blanks,refusals
        FROM stress_dw.v_question_counts ORDER BY release_id,position""",
    )
    check(warehouse == denominators and len(warehouse) == 81, "Question denominators")
    native = db.execute("""
        SELECT release_id,position,meaning,native_value,native_rank,count(*)
        FROM survey.eligible_answers WHERE status='valid' GROUP BY 1,2,3,4,5
    """).fetchall()
    categories = query(
        path,
        """SELECT release_id,position,meaning,native_value,native_rank,responses
        FROM stress_dw.v_native_distribution""",
    )
    check(
        len(categories) == len(native) and set(native) == set(categories),
        "Native response groups",
    )
    checks.extend(
        [
            ("release coverage matched", len(coverage), "pass"),
            ("item denominators matched", len(warehouse), "pass"),
            ("native response groups matched", len(categories), "pass"),
        ]
    )
    return coverage, checks


def run(build):
    os.umask(0o077)
    with psycopg.connect(os.getenv("STRESS_DSN", "dbname=stress_oltp")) as db:
        if build:
            check(not WAREHOUSE.exists(), "Warehouse already exists. Use --verify.")
            with tempfile.TemporaryDirectory(dir=HOME, prefix="build-") as work:
                stage = Path(work) / "store"
                stage.mkdir(mode=0o700)
                reconcile(db, stage, True)
                stage.rename(WAREHOUSE)
    check(WAREHOUSE.is_dir(), "No snapshot. Use --build.")
    with psycopg.connect(os.getenv("STRESS_DSN", "dbname=stress_oltp")) as db:
        rows, checks = reconcile(db, WAREHOUSE, False)
    version = query(WAREHOUSE, "SELECT version()")[0][0]
    for name, columns, records in [
        ("coverage", HEADER, rows),
        ("verification", ["check", "count", "result"], checks),
    ]:
        with (HERE / (name + ".csv")).open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            writer.writerows(records)
    print("ClickHouse", version, "|", len(checks), "checks passed")
    print(
        "Eligible submissions:",
        sum(r[5] for r in rows),
        "| Answer cells:",
        sum(r[7] for r in rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--build", action="store_true", help="Build a new persistent local snapshot"
    )
    mode.add_argument(
        "--verify",
        action="store_true",
        help="Compare the installed snapshot with PostgreSQL",
    )
    run(parser.parse_args().build)
