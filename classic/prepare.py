"""Install the classic menus on a Journey tree, without changing previous profiles."""
from pathlib import Path
import shutil
import sys

from atelier.prepare import change
from journey.prepare import FS, SCOPE, SHOP, CODE
from plus_assets import font_path, i4
from menu_assets import emit
from .art import tiles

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


def pause(s):
    start, old = s.split('static Gfx* Ootfa_DrawCheats(Gfx* gfx) {')
    if not old.rstrip().endswith('return gfx;\n}'):
        raise ValueError('Unexpected pause renderer')
    # Reuse the same text fitting and RDP state as the installed file menu.
    from journey.prepare import ROOT as journey
    shared = (journey/'window.inc').read_text()
    common = shared[shared.index('static Gfx* Nx_Ink'):shared.index('static Gfx* Nx_Halo')]
    text = shared[shared.index('static Gfx* Nx_Text'):shared.index('static Gfx* Nx_Options')]
    return start+common+text.replace('return Hub_Center(g,t,x,y,color);',
        'return Ootfa_Label(g,t,x-t->ink/2,y,color);')+(ROOT/'pause.inc').read_text()


def shop(s):
    start, old = s.split('    g=Gfx_SetupDL_39(g);')
    if not old.rstrip().endswith('return g;\n}'):
        raise ValueError('Unexpected shop renderer')
    anchor = '#include "nx_shop_labels.inc"'
    return change(start, anchor, anchor+'\n#include "classic_balance.inc"') + (ROOT/'shop.inc').read_text()


def history(s):
    anchor = 'void Nx_LogInput(u16 press) {'
    s = change(s, anchor, (ROOT/'journal.inc').read_text()+'\n'+anchor)
    return change(s, '        if (press & (BTN_DLEFT|BTN_DRIGHT))',
                  '        Classic_LogMove(press);\n        if (press & (BTN_DLEFT|BTN_DRIGHT))')


def water(s):
    anchor = '#include "ootfa_cheatbox.inc"'
    s = change(s, anchor, anchor+'\n'+(ROOT/'water.inc').read_text())
    end = '    CLOSE_DISPS(play->state.gfxCtx, "../z_kaleido_scope_PAL.c", 3254);'
    return change(s, end, '    OVERLAY_DISP = Classic_Water(play,OVERLAY_DISP);\n'+end)


FILES = {
    SCOPE+'z_kaleido_scope.c': water,
    SHOP+'nx_shop.inc': shop,
    CODE+'nx_history.inc': history,
    SCOPE+'ootfa_cheatbox.inc': pause,
    FS+'ootfa_options.inc': settings,
    FS+'ootfa_hub_draw.inc': window,
    FS+'nx_report.inc': report,
    FS+'z_file_choose.c': choose,
}


def stage(tree, restore=False, ref=None):
    base = tree/'.classic-base'
    if restore:
        for rel in FILES:
            shutil.copyfile(base/rel, tree/rel)
        shutil.rmtree(base)
        return
    if base.exists():
        raise ValueError('Classic already installed')
    edits = {rel: fn((tree/rel).read_text()) for rel,fn in FILES.items()}
    font = font_path(ref)
    emit(tree/SHOP/'classic_balance.inc',font,i4,[
        ('Balance',['مانده','کسری','تخفیف'],36,12)])
    emit(tree/SCOPE/'classic_journal.inc',font,i4,[
        ('LogHelp',['بالا و پایین   مرور نشان‌ها','Z   تازه‌ترین پیام'],122,12),
        ('FullLog',['برای ثبت پیام تازه یک نشان را بردار'],222,12)])
    emit(tree/SCOPE/'classic_water.inc',font,i4,[
        ('Water',[
            'راهنما   C بالا را نگه دار','راهنمای معبد آب','کنار نشان، لالایی زلدا را بنواز',
            '۱    پایین     بالای راهروی شرقی','۲    میانی     داخل برج مرکزی',
            '۳    بالا       بالکن غربی',
            'در برج، آب را تا طبقهٔ دوم بالا ببر',
            'در شرق، دیوار ترک‌خورده را پیدا کن',
            'از آبشار غربی به سوی قلاب بلند برو',
            'برای کلید بزرگ، راه شمال را بگرد',
            'در طبقهٔ بالا، از شیب لغزنده بگذر',
            'زیر سکوی شناور برج را بررسی کن',
            'برای بازگشت، C بالا را رها کن',
            'سبز نشان‌دهندهٔ سطح کنونی آب است',
            'برای باز شدن نرده، چشم جنوب را بزن',
        ],198,13)])
    tiles(tree, tree/SCOPE)
    for rel, data in edits.items():
        (base/rel).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(tree/rel, base/rel)
        (tree/rel).write_text(data)


if __name__=='__main__':
    if sys.argv[1] not in ('install','restore'):
        raise ValueError('Expected install or restore')
    stage(Path(sys.argv[2]), sys.argv[1]=='restore', Path(sys.argv[3]) if sys.argv[1]=='install' else None)
