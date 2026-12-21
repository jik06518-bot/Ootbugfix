#!/usr/bin/env bash
# Build the private wheel variant from a clean, prepared Plus tree.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
source_tree=$(realpath "${1:?Plus tree after enable_plus.py}")
ref=$(realpath "${2:?pinned Persian source}")
flips=$(realpath "${3:?Flips executable}")
cd "$repo"
py="$source_tree/.venv/bin/python"
export PYTHONPATH="$repo:$ref/src"
profile=${4:-wheel}
case "$profile" in
    wheel|refine|atelier|polish|extra|hub|next|classic) ;;
    *) echo 'Expected wheel, refine, atelier, polish, extra, hub, next or classic' >&2; exit 2 ;;
esac
stage="$profile"
if [[ "$profile" == hub || "$profile" == next || "$profile" == classic ]]; then stage=extra; fi
journey=false
if [[ "$profile" == next || "$profile" == classic ]]; then journey=true; fi
work="$repo/private/$profile"
mkdir -p "$work/private"
for version in us10 us12; do
    test -f "$repo/private/$version.z64"
    if [[ ! "$work/private/$version.z64" -ef "$repo/private/$version.z64" ]]; then
        ln -s "$repo/private/$version.z64" "$work/private/$version.z64"
    fi
done
# Do not overwrite another build or mix two trees.
tree="$work/tree"
mkdir "$tree"
trap 'rm -rf -- "$tree"' EXIT
cp -a --reflink=auto "$source_tree/." "$tree/"
git -C "$tree" apply --no-index "$repo/extras/field.patch" "$repo/radial/hooks.patch"
cp radial/ootfa_wheel.inc "$tree/src/code/"
if [[ "$profile" != wheel ]]; then
    git -C "$tree" apply --no-index "$repo/refine/features.patch"
    "$py" -m refine.assets "$tree" "$ref"
    python3 qa/comfort.py "$tree"
    python3 refine/check.py "$tree"
else
    "$py" -c 'from radial.art import generate; from pathlib import Path; import sys
generate(Path(sys.argv[1]),Path(sys.argv[2]))' "$tree/src/code/ootfa_wheel_art.inc" "$ref"
fi
if [[ "$stage" == atelier || "$stage" == polish || "$stage" == extra ]]; then
    "$py" -m atelier.prepare install "$tree" "$ref"
fi
if [[ "$stage" == polish || "$stage" == extra ]]; then
    "$py" -m polish.unit "$tree"
    "$py" -m polish.prepare install "$tree" "$ref"
fi
if [[ "$stage" == extra ]]; then
    "$py" -m title.extra install "$tree" "$ref"
fi
if [[ "$profile" == hub || "$journey" == true ]]; then
    "$py" -m hub.prepare install "$tree" "$ref"
    "$py" -m hub.unit "$tree"
fi
if [[ "$journey" == true ]]; then
    "$py" -m journey.prepare install "$tree" "$ref"
    "$py" -m journey.unit "$tree"
fi
if [[ "$profile" == classic ]]; then
    "$py" -m classic.prepare install "$tree" "$ref"
    "$py" -m journey.unit "$tree"
fi
make -C "$tree" -j4 VERSION=ntsc-1.2 REGION=US COMPARE=0
if [[ "$stage" == extra ]]; then
    if [[ "$profile" == classic ]]; then "$py" -m classic.prepare restore "$tree"; fi
    if [[ "$journey" == true ]]; then "$py" -m journey.prepare restore "$tree" "$ref"; fi
    if [[ "$profile" == hub || "$journey" == true ]]; then "$py" -m hub.prepare restore "$tree" "$ref"; fi
    "$py" -m title.extra restore "$tree" "$ref"
fi
if [[ "$stage" == polish || "$stage" == extra ]]; then
    "$py" -m polish.prepare restore "$tree" "$ref"
fi
if [[ "$stage" == atelier || "$stage" == polish || "$stage" == extra ]]; then
    "$py" -m atelier.prepare restore "$tree" "$ref"
fi
if [[ "$profile" != wheel ]]; then
    git -C "$tree" apply --no-index -R "$repo/refine/features.patch"
fi
# The base packager validates the Plus source stack independently.
git -C "$tree" apply --no-index -R "$repo/radial/hooks.patch" "$repo/extras/field.patch"
(cd "$work" && "$py" "$repo/package12.py" "$tree" "$ref" --plus)
if [[ "$stage" == atelier || "$stage" == polish || "$stage" == extra ]]; then
    cp "$tree/build/ntsc-1.2/oot-ntsc-1.2.map" "$work/game.map"
    args=()
    if [[ "$stage" == polish ]]; then args+=(--polish); fi
    if [[ "$stage" == extra ]]; then args+=("--$profile"); fi
    "$py" -m atelier.pack --flips "$flips" "${args[@]}"
    if [[ "$profile" == classic ]]; then "$py" -m classic.verify; fi
else
    cp "$tree/build/ntsc-1.2/oot-ntsc-1.2.map" "$work/wheel.map"
    "$py" -m radial.pack "$ref" "$flips" --profile "$profile"
fi
