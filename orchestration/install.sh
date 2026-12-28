#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
test "$(id -un)" = airflow
test -x .runtime/stress-p3/bin/python
test -x .runtime/stress-ch/bin/clickhouse
test -f etl/run.py
target="$HOME/airflow/dags/student_stress.py"
if [[ -e "$target" ]] && ! grep -q 'Student stress Phase 6' "$target"; then
    echo "The destination belongs to another project." >&2
    exit 1
fi
"$HOME/venv/bin/python" -B orchestration/dags/student_stress.py
if [[ -e "$target" ]] && cmp -s orchestration/dags/student_stress.py "$target"; then
    echo "Airflow already has this DAG file."
    exit 0
fi
temp=$(mktemp "$HOME/airflow/dags/.stress-XXXXXX")
trap 'rm -f "$temp"' EXIT
cat orchestration/dags/student_stress.py > "$temp"
mv "$temp" "$target"
cmp orchestration/dags/student_stress.py "$target"
echo "Installed $target"
