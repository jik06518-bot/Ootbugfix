"""Install Plus into an isolated copy of the US 1.2 tree prepared by port.py."""
from pathlib import Path
import shutil
import subprocess
import sys

from plus_assets import generate

ROOT = Path(__file__).resolve().parent / 'enhancements'
PATCHES = [ROOT / (p + '.patch') for p in ('fixes', 'controls', 'renderer', 'contrast', 'comfort', 'stability')]


def apply(tree, ref):
    rev = subprocess.check_output(['git', '-C', tree, 'rev-parse', 'HEAD'], text=True).strip()
    if rev != '9c488d1fc73b1706eeabaf6cda76798161ca1ede':
        raise ValueError('Expected zeldaret/oot at the pinned revision')
    header = tree / 'include/ootfa_controls.h'
    generated = [header, tree / 'src/code/ootfa_digits.inc',
                 tree / 'src/overlays/gamestates/ovl_file_choose/ootfa_keyboard_hint.inc']
    if any(f.exists() or f.is_symlink() for f in generated):
        raise FileExistsError('Use a fresh private build copy after port.py')
    git = ['git', '-C', tree, 'apply']
    subprocess.run([*git, '--check', *PATCHES], check=True)
    generate(tree,ref)
    shutil.copyfile(ROOT / header.name, header)
    subprocess.run([*git, *PATCHES], check=True)


if __name__ == '__main__':
    apply(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
