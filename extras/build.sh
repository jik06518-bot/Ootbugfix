#!/usr/bin/env bash
# Build the optional USA 1.2 gameplay patch from an already prepared Plus source tree.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
source_tree=$(realpath "${1:?Plus tree after enable_plus.py}")
ref=$(realpath "${2:?pinned Persian source}")
flips=$(realpath "${3:?Flips executable}")
cd "$repo"
py="$source_tree/.venv/bin/python"
export PYTHONPATH="$repo:$ref/src"
mkdir -p private/qol/private
for version in us10 us12; do
    original="$repo/private/$version.z64"
    linked="$repo/private/qol/private/$version.z64"
    test -f "$original"
    if [[ ! "$linked" -ef "$original" ]]; then
        ln -s "$original" "$linked"
    fi
done
# Compile in a disposable copy. The previous Plus and Remastered builds stay intact.
tree=$(mktemp -d "$repo/private/qol/source.XXXXXXXX")
trap 'rm -rf -- "$tree"' EXIT
cp -a --reflink=auto "$source_tree/." "$tree/"
git -C "$tree" apply --no-index "$repo/extras/field.patch"
make -C "$tree" -j4 VERSION=ntsc-1.2 REGION=US COMPARE=0
# package12 checks the original Plus patch stack in reverse on the sources.
git -C "$tree" apply --no-index -R "$repo/extras/field.patch"
(cd private/qol && "$py" "$repo/package12.py" "$tree" "$ref" --plus)
cp "$tree/build/ntsc-1.2/oot-ntsc-1.2.map" private/qol/field.map
"$py" -m extras.field "$tree" "$ref" "$flips"
