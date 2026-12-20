"""Install the classic menus on a Journey tree, without changing previous profiles."""
from pathlib import Path
import shutil
import sys

from atelier.prepare import change
from journey.prepare import FS, SCOPE

ROOT = Path(__file__).parent


def settings(s):
    # The display function was the last definition. Keep every input/value function.
    keep, old = s.split('static Gfx* Ootfa_DrawOptions(Gfx* gfx) {')
    if not old.rstrip().endswith('return gfx;\n}') or '\n}\n' in old.rstrip()[:-1]:
        raise ValueError('Unexpected code after options renderer')
    return keep.rstrip()+'\n'


def window(s):
    s = change(s,'g=Nx_Text(g,name,207,y,110,','g=Nx_Text(g,name,211,y,102,')
    return s+'\n'+(ROOT/'settings.inc').read_text()


def choose(s):
    return change(s,'Ootfa_DrawOptions(POLY_OPA_DISP);',
                  'Classic_Settings(this,POLY_OPA_DISP);')


def report(s):
    # Leave room for the rivet on the plate and for three-digit percentages.
    s = change(s,'g=Hub_Center(g,&sFaStat[0],224,149,','g=Nx_Text(g,&sFaStat[0],226,149,65,')
    s = change(s,'g=Hub_Center(g,&sFaStat[0],232,146,','g=Nx_Text(g,&sFaStat[0],234,146,61,')
    s = change(s,'g=Nx_Number(g,196,146,score);','g=Nx_Number(g,201,146,score);')
    s = change(s,'g=Nx_Number(g,188,149,score);','g=Nx_Number(g,191,149,score);')
    return s


FILES = {
    FS+'ootfa_options.inc': settings,
    FS+'ootfa_hub_draw.inc': window,
    FS+'nx_report.inc': report,
    FS+'z_file_choose.c': choose,
}


def stage(tree, restore=False):
    base = tree/'.classic-base'
    if restore:
        for rel in FILES:
            shutil.copyfile(base/rel, tree/rel)
        shutil.rmtree(base)
        return
    if base.exists():
        raise ValueError('Classic already installed')
    edits = {rel: fn((tree/rel).read_text()) for rel,fn in FILES.items()}
    for rel, data in edits.items():
        (base/rel).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(tree/rel, base/rel)
        (tree/rel).write_text(data)


if __name__=='__main__':
    if sys.argv[1] not in ('install','restore'):
        raise ValueError('Expected install or restore')
    stage(Path(sys.argv[2]), sys.argv[1]=='restore')
