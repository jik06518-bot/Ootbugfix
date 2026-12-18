"""Compile the actual pause-input and resource handlers against small host stubs."""
from pathlib import Path
import subprocess
import sys
import tempfile

tree = Path(sys.argv[1])
settings = (tree/'include/ootfa_settings.h').read_text().replace('#include "ultra64.h"', '')
box = (tree/'src/overlays/misc/ovl_kaleido_scope/ootfa_cheatbox.inc').read_text()
params = (tree/'src/code/z_parameter.c').read_text()


def section(source, start, end):
    a = source.index(start)
    return source[a:source.index(end, a)]


chunks = [settings, (tree/'src/code/ootfa_preferences.inc').read_text(),
          section(box, 'static u8 sFaChoice;', 'static Gfx* Ootfa_DrawCheats'),
          section(params, 's32 Health_ChangeBy(', 'void Health_GiveHearts('),
          section(params, 'void Rupees_ChangeBy(', 'void Magic_Fill(')]
source = Path(__file__).with_suffix('.c').read_text().replace('/* INSERT */', '\n'.join(chunks))
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'cheatbox'
    subprocess.run(['cc','-xc','-std=c99','-O2','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                    '-', '-o',exe], input=source, text=True, check=True)
    subprocess.run([exe], check=True)
