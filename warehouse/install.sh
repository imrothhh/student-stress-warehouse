#!/bin/bash
# Project-private installation of the tested x86_64 binary. No service or exposed ports.
set -euo pipefail
umask 077
[[ $(uname -m) == x86_64 ]] || { echo 'This package requires x86_64.' >&2; exit 1; }
base="$(cd "$(dirname "$0")/.." && pwd)/.runtime/stress-ch"
mkdir -p "$base/bin"
file="$base/package.deb"
if [[ ! -f "$file" ]]; then
    curl --fail --silent --show-error --location --retry 2 \
         'https://packages.clickhouse.com/deb/pool/main/c/clickhouse/clickhouse-common-static_26.12.6.9_amd64.deb' \
         --output "$file"
fi
echo "3b73ebb15b37789006cdbf18d0f26713af910eb0aecefa3683dffb35356bcea7  $file" | sha256sum --check -
if [[ ! -e "$base/bin/clickhouse" ]]; then
    dpkg-deb --fsys-tarfile "$file" | tar -x -C "$base/bin" --strip-components=3 ./usr/bin/clickhouse
fi
"$base/bin/clickhouse" local --query 'SELECT version()'
