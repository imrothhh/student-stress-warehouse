"""WSL subprocess for the pinned warehouse. Send only aggregates to the analysis process."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import psycopg

from warehouse import snapshot as ch


def extract():
    state = ROOT / ".runtime/phase5"
    pointer = state / "CURRENT"
    key = pointer.read_text().strip()
    ch.check(re.fullmatch("[0-9a-f]{32}", key), "Invalid release pointer")
    path = state / key
    ch.check(path.is_dir() and not path.is_symlink(), "Missing warehouse")
    with psycopg.connect(os.environ.get("STRESS_DSN", "dbname=stress_oltp")) as db:
        coverage, checks = ch.reconcile(db, path, False)
    ch.check(
        len(checks) == 27 and all(r[2] == "pass" for r in checks), "Phase 4 gate failed"
    )
    result = subprocess.run(
        [
            str(ch.BINARY),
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
            "--queries-file",
            str(ROOT / "analytics/analysis.sql"),
        ],
        capture_output=True,
        check=False,
    )
    ch.check(
        result.returncode == 0,
        "Aggregate query failed. Close any open ClickHouse Local session.",
    )
    ch.check(pointer.read_text().strip() == key, "Publication changed during analysis")
    return {
        "version": key,
        "coverage": coverage,
        "checks": checks,
        "results": [json.loads(line) for line in result.stdout.splitlines() if line],
    }


if __name__ == "__main__":
    os.umask(0o077)
    print(json.dumps(extract(), ensure_ascii=True))
