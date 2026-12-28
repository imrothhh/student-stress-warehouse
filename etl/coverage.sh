#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
key=$(cat .runtime/phase5/CURRENT)
[[ "$key" =~ ^[0-9a-f]{32}$ ]] || exit 1
base=".runtime/phase5/$key"
test -d "$base/metadata"
exec .runtime/stress-ch/bin/clickhouse local --path "$base" --max_threads 2 --query \
'SELECT release_id,retained,submissions,cells,valid_answers,blanks,refusals
 FROM stress_dw.v_coverage ORDER BY release_id FORMAT PrettyCompact'
