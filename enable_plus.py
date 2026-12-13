"""Install Plus into an isolated copy of the US 1.2 tree prepared by port.py."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from plus_assets import generate, font_path, i4
from menu_assets import emit

ROOT = Path(__file__).resolve().parent / 'enhancements'
PATCHES = [ROOT / (p + '.patch') for p in ('fixes', 'controls', 'renderer', 'contrast', 'comfort', 'stability', 'menu', 'display')]


def install_assets(tree, ref):
    choose = tree/'src/overlays/gamestates/ovl_file_choose'
    generate(tree, ref)
    emit(choose/'ootfa_labels.inc', font_path(ref), i4)
    for folder, name in [(tree/'include', 'ootfa_controls.h'),
                         (tree/'include', 'ootfa_settings.h'),
                         (tree/'src/code', 'ootfa_preferences.inc'),
                         (choose, 'ootfa_options.inc')]:
        shutil.copyfile(ROOT/name, folder/name)


def apply(tree, ref):
    rev = subprocess.check_output(['git', '-C', tree, 'rev-parse', 'HEAD'], text=True).strip()
    if rev != '9c488d1fc73b1706eeabaf6cda76798161ca1ede':
        raise ValueError('Expected zeldaret/oot at the pinned revision')
    header = tree / 'include/ootfa_controls.h'
    generated = [header, tree / 'include/ootfa_settings.h', tree / 'src/code/ootfa_preferences.inc',
                 tree / 'src/overlays/gamestates/ovl_file_choose/ootfa_options.inc',
                 tree / 'src/overlays/gamestates/ovl_file_choose/ootfa_labels.inc', tree / 'src/code/ootfa_digits.inc',
                 tree / 'src/overlays/gamestates/ovl_file_choose/ootfa_keyboard_hint.inc']
    if any(f.exists() or f.is_symlink() for f in generated):
        raise FileExistsError('Use a fresh private build copy after port.py')
    patch_tree(tree, ref)


def patch_tree(tree, ref, reverse=False):
    """Apply layered diffs sequentially on scratch files before updating a build."""
    files = {line[6:] for patch in PATCHES for line in patch.read_text().splitlines()
             if line.startswith('--- a/')}
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work)
        for file in files:
            (stage/file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(tree/file, stage/file)
        args = ['git', 'apply', '--no-index']
        if reverse:
            args.append('--reverse')
        for patch in (reversed(PATCHES) if reverse else PATCHES):
            subprocess.run([*args, patch], cwd=stage, check=True)
        if not reverse:
            (stage/'include').mkdir(exist_ok=True)
            install_assets(stage, ref)
            for path in stage.rglob('*'):
                if path.is_file():
                    shutil.copyfile(path, tree/path.relative_to(stage))


if __name__ == '__main__':
    apply(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
