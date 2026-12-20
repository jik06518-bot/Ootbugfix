"""Install the unified Extras screen after the native file-select button."""
from pathlib import Path
import shutil
import sys
from atelier.prepare import change, atlas_groups
from menu_assets import CHEATS, emit
from plus_assets import font_path, i4

ROOT = Path(__file__).parent
FS = 'src/overlays/gamestates/ovl_file_choose/'
FILES = {'core':'src/code/ootfa_atelier.inc','options': FS+'ootfa_options.inc',
         'choose':FS+'z_file_choose.c'}


def core(src):
    # Keep resident settings and the centering helper used by the wheel.
    first = src.index('u8 gAt[')
    end = src.index('static u8 sAtPage')
    center = src.index('static Gfx* Atelier_Center')
    return src[first:end] + src[center:src.index('Gfx* Atelier_Draw')]


def options(src):
    # Use one implementation for both the original Options and the new tabs.
    signature = 'void Ootfa_OptionsInput(FileSelectState* fs) {'
    begin = src.index('        if (row == 0) {',src.index(signature))
    end = src.index('\n    } else {\n        return;',begin)
    body = '\n'.join(line[4:] for line in src[begin:end].splitlines())
    src = src[:begin]+'        Ootfa_Adjust(row, step);'+src[end:]
    return change(src,signature,'static void Ootfa_Adjust(s32 row, s32 step) {\n'+body+'\n}\n\n'+signature)


def choose(src):
    return change(src, '#include "ootfa_options.inc"', '''#include "ootfa_options.inc"
#include "ootfa_hub_labels.inc"
#include "ootfa_hub_options.inc"
#include "ootfa_hub_draw.inc"''')


def labels():
    native = CHEATS[0][1]
    # Only game settings and guide text belong in this overlay. No title prompts.
    return [g for g in atlas_groups() if g[0] in ('AtRow','AtValue','AtInfo')] + [
        ('HubTab',['ظاهر','کنترل','چیت ۱','چیت ۲','دید','نشانه','نمایش','خواندن',
                   'حرکت','امکانات','راهنما','نکته‌ها'],59,14),
        ('HubHelp',['L و R صفحه    Z گروه    A تغییر    B بازگشت',
                    'L و R صفحه     Z گروه     B بازگشت'],254,13),
        ('HubCheat',native[:8],126,14),
        ('HubTune',native[27:33],126,14),
        ('HubRow',['رنگ تیغه','رنگ‌های موبایل','کاهش چشمک','مطالعهٔ آرام',
                   'ورق زدن منو','آسیب دریافتی','ماهیگیری آسان'],126,14),
        ('HubValue',['عادی','آهسته','سریع','خاموش','کم','زیاد','عادی','کمرنگ',
                     'نیمه‌شفاف','خودکار','عادی','کوتاه','فوری',
                     'طبق تنظیمات','نصف','دو برابر','چهار برابر'],96,14),
    ]


def stage(tree, ref, restore=False):
    base = tree/'.hub-base'
    folder = tree/FS
    if restore:
        for rel in FILES.values():
            shutil.copyfile(base/rel,tree/rel)
        shutil.rmtree(base)
        return
    if base.exists():
        raise ValueError('Hub already installed')
    edits = {rel:globals()[key]((tree/rel).read_text()) for key,rel in FILES.items()}
    emit(folder/'ootfa_hub_labels.inc',font_path(ref),i4,labels())
    for name in ('options','draw'):
        shutil.copyfile(ROOT/(name+'.inc'),folder/('ootfa_hub_'+name+'.inc'))
    for rel,src in edits.items():
        (base/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(tree/rel,base/rel)
        (tree/rel).write_text(src)


if __name__ == '__main__':
    stage(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[1]=='restore')
