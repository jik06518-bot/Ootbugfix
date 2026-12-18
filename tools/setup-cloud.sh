#!/bin/bash
set -euo pipefail
cd /workspace/Ootbugfix
ROOT="$HOME/.local/share/ootfa12"
mkdir -p "$ROOT"
python3 -m unittest -q
fetch_pinned () {
    local dir="$ROOT/$1" upstream="$2" rev="$3"
    if [ ! -e "$dir" ]; then
        git init -q "$dir"
        git -C "$dir" remote add origin "https://github.com/$upstream.git"
        git -C "$dir" fetch -q --depth=1 origin "$rev"
        git -C "$dir" checkout -q --detach "$rev"
    fi
    test "$(git -C "$dir" rev-parse HEAD)" = "$rev"
}
fetch_pinned oot zeldaret/oot 9c488d1fc73b1706eeabaf6cda76798161ca1ede
fetch_pinned zelda Haj-amirreza/zelda 5020bfa67c2f1ca2cadce2943e6ca8aa4fecd617
fetch_pinned flips Alcaro/Flips ff216a75df0987047a67d7923567dc4482ce07ac
if ! git -C "$ROOT/oot" cat-file -e '14759abf9abb4295de142cdc1452998630ea70fb^{commit}' 2>/dev/null; then
    git -C "$ROOT/oot" fetch -q --depth=1 origin 14759abf9abb4295de142cdc1452998630ea70fb
fi
if ! git -C "$ROOT/flips" show-ref --verify --quiet refs/heads/master; then
    git -C "$ROOT/flips" branch master HEAD
fi
make -s -C "$ROOT/flips" -j2 TARGET=cli
if [ ! -x "$ROOT/tools/usr/bin/mips-linux-gnu-ld" ] || [ ! -f "$ROOT/tools/usr/include/libxml2/libxml/parser.h" ]; then
    (
        cd "$ROOT"
        mkdir -p packages lists/partial tools apt-cache/archives/partial
        echo 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main' >trixie.list
        opts=(-o Dir::Cache="$ROOT/apt-cache" -o Dir::Etc::sourcelist="$ROOT/trixie.list" -o Dir::Etc::sourceparts=- -o Dir::State::lists="$ROOT/lists" -o APT::Sandbox::User="$(id -un)" -o Acquire::Languages=none)
        apt-get "${opts[@]}" -qq update
        cd packages
        apt-get "${opts[@]}" -qq download binutils-mips-linux-gnu libxml2-dev
        for pkg in *.deb; do dpkg-deb -x "$pkg" "$ROOT/tools"; done
    )
fi
cat >"$ROOT/env.sh" <<'ENV'
export OOTFA_ROOT="$HOME/.local/share/ootfa12"
export PATH="$OOTFA_ROOT/tools/usr/bin:$PATH"
export LD_LIBRARY_PATH="$OOTFA_ROOT/tools/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LIBRARY_PATH="$OOTFA_ROOT/tools/usr/lib/x86_64-linux-gnu"
export CPATH="$OOTFA_ROOT/tools/usr/include/libxml2"
export PYTHONPATH="$OOTFA_ROOT/zelda/src"
ENV
source "$ROOT/env.sh"
mips-linux-gnu-ld --version | sed -n '1p'
test -x "$ROOT/flips/flips"
if [ ! -x "$ROOT/venv/bin/python" ]; then python3 -m venv "$ROOT/venv"; fi
"$ROOT/venv/bin/python" -m pip install -q --disable-pip-version-check -r "$ROOT/oot/requirements.txt" 'arabic-reshaper==3.0.1' 'python-bidi==0.6.11' 'Pillow==12.0.0' 'ipl3checksum==1.3.1' 'crunch64==0.6.2'
"$ROOT/venv/bin/python" -c 'from PIL import features; assert features.check("raqm"); import ootfa.bps, ipl3checksum, crunch64, enable_plus'
