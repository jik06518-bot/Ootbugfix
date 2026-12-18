#!/usr/bin/env bash
set -euo pipefail
tree=${1:?Plus build tree}
ref=${2:?OoTFA reference}
flips=${3:?Flips executable}
python="$tree/.venv/bin/python"
export PYTHONPATH="$ref/src"
"$python" -m unittest -q
for check in comfort cheatbox stability collision; do "$python" "qa/$check.py" "$tree"; done
"$python" qa/runtime.py "$tree" "$ref"
"$python" qa/forest.py "$ref"
tmp=$(mktemp -d private/check.XXXXXXXX)
trap 'rm -f "$tmp/applied.z64"; rmdir "$tmp"' EXIT
"$flips" --apply ootfa-us12-plus.bps private/us12.z64 "$tmp/applied.z64"
cmp "$tmp/applied.z64" private/ootfa-us12-plus.z64
sha256sum ootfa-us12-plus.bps "$tmp/applied.z64"
