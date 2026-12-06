#!/usr/bin/env bash
# Analyse every new .asc file in INCOMING and move it to DONE together with a
# gap report (.txt) and a CSV. Used by the systemd path unit example.
set -euo pipefail
INCOMING="${INCOMING:-/srv/can-traces/incoming}"
DONE="${DONE:-/srv/can-traces/done}"
THRESHOLD="${THRESHOLD:-0.5}"
TOOL="${TOOL:-/opt/can-trace-gap-detector/find_can_gaps.py}"

mkdir -p "$DONE"
shopt -s nullglob
for f in "$INCOMING"/*.asc; do
    base="$(basename "$f" .asc)"
    /usr/bin/python3 "$TOOL" "$f" --threshold "$THRESHOLD" --csv "$DONE/$base.gaps.csv" \
        > "$DONE/$base.gaps.txt" 2>&1 || true
    mv -- "$f" "$DONE/"
done
