The isolated cloud task has an existing checkout in /workspace/Ootbugfix. Use it in place. Do not propose or create Git worktrees unless asked. There is no service or port. In bash run

cd /workspace/Ootbugfix
git status --short --branch
source "$HOME/.local/share/ootfa12/env.sh"
python3 -m unittest -q
"$OOTFA_ROOT/venv/bin/python" -c 'from PIL import features; assert features.check("raqm"); import ootfa.bps, ipl3checksum, crunch64, enable_plus'
mips-linux-gnu-ld --version | sed -n '1p'

Follow NEXT.md, PLUS.md and QA.md for the US Rev 2 build, input hashes, patch generation and optional emulator checks. The installer prepares a private prefix, an analysis venv and pinned public sources. Use "$OOTFA_ROOT/zelda" as the reference and "$OOTFA_ROOT/flips/flips" as the CLI. Keep "$OOTFA_ROOT/oot" pristine. Build in a separate disposable copy of that external source as described in NEXT.md, with its own .venv. Only use the user's local legal inputs under ignored private/ when available. They are never downloaded by setup. Keep games, extracted data, saves, screenshots and other private outputs out of commits. Never overwrite an existing build or save. Check the SHA256 in PLUS.md after applying the BPS. The emulator and controller plugin are optional and have no persistent process. Do not rely on /tmp files surviving.
