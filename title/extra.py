"""Optional seventh native file-select entry on top of Polish, separate from the art."""
from pathlib import Path
import shutil
import sys
from atelier.prepare import change
from plus_assets import font_path, ink, write_include

FS = 'src/overlays/gamestates/ovl_file_choose/'
FILES = {'play':'src/code/z_play.c', 'panel':'src/code/ootfa_atelier.inc',
         'buttons': FS+'file_select.h', 'choose': FS+'z_file_choose.c'}


def play(src):
    src = change(src,'''        if (!(gSaveContext.gameMode == GAMEMODE_TITLE_SCREEN && Atelier_Input(&this->state.input[0],0)) &&
            !Wheel_Input(this)) {''', '''        if (!Wheel_Input(this)) {''')
    a = src.index('    if (gSaveContext.gameMode == GAMEMODE_TITLE_SCREEN) {',src.index('    Play_Draw(this);'))
    b = src.index('    PLAY_LOG(4587);',a)
    return src[:a]+src[b:]


def buttons(src):
    return change(src, '    /* 5 */ FS_BTN_MAIN_OPTIONS\n',
                  '    /* 5 */ FS_BTN_MAIN_OPTIONS,\n    /* 6 */ FS_BTN_MAIN_EXTRA\n')


def panel(src):
    src = change(src, '''// Return true even on the closing frame to avoid activating a file or erasing a save.
s32 Atelier_Input(Input* input, s32 options) {''', '''void Atelier_Open(void) {
    gAtOpen = true;
    sAtPage = sAtRow = 0;
}

void Atelier_Input(Input* input, s32 x, s32 y) {''')
    src = change(src, '''    if (!gAtOpen) {
        if (!(press & (options ? BTN_Z : BTN_L))) return false;
        gAtOpen = true;
        sAtPage = sAtRow = 0;
    } else if (press & (BTN_B | BTN_START)) {''', '''    if (!press) {
        if (ABS(y) > 30) press = y>0 ? BTN_DUP : BTN_DDOWN;
        else if (ABS(x) > 30) press = x>0 ? BTN_DRIGHT : BTN_DLEFT;
    }
    if (press & (BTN_B | BTN_START)) {''')
    src = change(src,'    return true;\n}', '}')
    src = change(src,'Gfx* Atelier_Draw(Gfx* g, s32 options)', 'Gfx* Atelier_Draw(Gfx* g)')
    a = src.index('    } else {\n        g = Ootfa_Box(g, 19, 18')
    b = src.index('    gDPPipeSync(g++);',a)
    src = src[:a]+'    }\n'+src[b:]
    a = src.index('    if (!gAtOpen) {')
    b = src.index('        for (i=0; i<4; i++)',a)
    return src[:a]+'    {\n'+src[b:]


def choose(src):
    src = change(src,'''s32 Atelier_Input(Input* input, s32 options);
Gfx* Atelier_Draw(Gfx* g, s32 options);''','')
    src = change(src,'#include "file_select_state.h"', '''#include "file_select_state.h"
#include "ootfa_settings.h"
#include "ootfa_extra_button.inc"

void Atelier_Open(void);
void Atelier_Input(Input* input, s32 x, s32 y);
Gfx* Atelier_Draw(Gfx* g);''')
    # Handle before any slot lookup. Never put index 6 into the six-element
    # native offset array or let a closing Start/A activate the file beneath.
    src = change(src, '        if (this->buttonIndex <= FS_BTN_MAIN_FILE_3) {',
'''        if (this->buttonIndex == FS_BTN_MAIN_EXTRA) {
            SFX_PLAY_CENTERED(NA_SE_SY_FSEL_DECIDE_L);
            Atelier_Open();
            return;
        }
        if (this->buttonIndex <= FS_BTN_MAIN_FILE_3) {''')
    src = change(src,'this->buttonIndex = FS_BTN_MAIN_OPTIONS;', 'this->buttonIndex = FS_BTN_MAIN_EXTRA;')
    src = change(src,'this->buttonIndex > FS_BTN_MAIN_OPTIONS', 'this->buttonIndex > FS_BTN_MAIN_EXTRA')
    src = change(src,'''        }

        if (this->buttonIndex == FS_BTN_MAIN_COPY) {''','''        } else if ((this->stickAdjX > 30 && this->buttonIndex == FS_BTN_MAIN_OPTIONS) ||
                   (this->stickAdjX < -30 && this->buttonIndex == FS_BTN_MAIN_EXTRA)) {
            SFX_PLAY_CENTERED(NA_SE_SY_FSEL_CURSOR);
            this->buttonIndex = this->stickAdjX > 0 ? FS_BTN_MAIN_EXTRA : FS_BTN_MAIN_OPTIONS;
        }

        if (this->buttonIndex == FS_BTN_MAIN_COPY) {''')
    # Four additional vertices after the warning. Keep the existing cursors,
    # warning and copy/erase confirm indices completely unchanged.
    src = change(src, '0x0274, 0x0278, 0x027C };','0x0274, 0x0278, 0x027C, 0x0288 };')
    src = change(src, '0x288 * sizeof(Vtx)', '0x28C * sizeof(Vtx)')
    src = change(src, 'phi_t2 < 0x288;', 'phi_t2 < 0x28C;')
    src = change(src, '    phi_t2 += 4;\n\n    if (((this->menuMode == FS_MENU_MODE_CONFIG)', '''    for (phi_t5 = 0; phi_t5 < 4; phi_t5++) {
        Vtx* v = &this->windowContentVtx[0x288 + phi_t5];
        v->v.ob[0] = phi_t0 + 72 + ((phi_t5 & 1) ? 112 : 0);
        v->v.ob[1] = this->windowContentVtx[phi_t2 + phi_t5].v.ob[1];
        v->v.tc[0] = (phi_t5 & 1) ? 112 * 32 : 0;
    }
    phi_t2 += 4;

    if (((this->menuMode == FS_MENU_MODE_CONFIG)''')
    src = change(src,'        this->windowContentVtx[phi_t2 + 2].v.tc[1] = this->windowContentVtx[phi_t2 + 3].v.tc[1] = 0x300;',
'''        this->windowContentVtx[phi_t2 + 2].v.tc[1] = this->windowContentVtx[phi_t2 + 3].v.tc[1] = 0x300;
        if (phi_t5 == 0x288) {
            for (phi_t0 = 0; phi_t0 < 4; ++phi_t0) {
                this->windowContentVtx[phi_t2 + phi_t0].v.ob[0] =
                    this->windowContentVtx[phi_t5 + phi_t0].v.ob[0] + ((phi_t0 & 1) ? 4 : -4);
            }
        }''')
    src = change(src,'&this->windowContentVtx[0x274], 20, 0);','&this->windowContentVtx[0x274], 24, 0);')
    src = change(src,'    // draw highlight over currently selected button', '''    // Same IA16 pass, window transform and fade as Options.
    if (this->optionButtonAlpha > 0) {
        gDPPipeSync(POLY_OPA_DISP++);
        gDPLoadTextureBlock(POLY_OPA_DISP++, sFaExtraButton, G_IM_FMT_IA, G_IM_SIZ_16b, 112, 16, 0,
                            G_TX_CLAMP, G_TX_CLAMP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
        gSP1Quadrangle(POLY_OPA_DISP++, 20, 22, 23, 21, 0);
    }

    // draw highlight over currently selected button''')
    src = change(src,'''    if (!(this->menuMode == FS_MENU_MODE_CONFIG &&
          (this->configMode == CM_MAIN_MENU || this->configMode == CM_OPTIONS_MENU) &&
          Atelier_Input(input, this->configMode == CM_OPTIONS_MENU))) {''',
'''    if (gAtOpen) {
        Atelier_Input(input, this->stickAdjX, this->stickAdjY);
    } else {''')
    return change(src,'''    if (this->menuMode == FS_MENU_MODE_CONFIG &&
        (this->configMode == CM_MAIN_MENU || this->configMode == CM_OPTIONS_MENU)) {
        POLY_OPA_DISP = Atelier_Draw(POLY_OPA_DISP, this->configMode == CM_OPTIONS_MENU);
    }''', '''    if (gAtOpen) {
        POLY_OPA_DISP = Atelier_Draw(POLY_OPA_DISP);
    }''')


def stage(tree,ref,restore=False):
    base = tree/'.extra-base'
    if restore:
        for rel in FILES.values():
            shutil.copyfile(base/rel,tree/rel)
        shutil.rmtree(base)
        return
    if base.exists():
        raise ValueError('Already installed')
    edits = {rel:globals()[key]((tree/rel).read_text()) for key,rel in FILES.items()}
    hooks = ('Atelier_Draw(', 'Atelier_Input(', 'Atelier_Open(')
    if any(hook in edits[FILES['play']] for hook in hooks) or 'sFaAtHelp[0]' in edits[FILES['panel']]:
        raise ValueError('Floating Atelier hint or title hook still present')
    text = ink(font_path(ref),'قابلیت‌های مازاد',14,104,15)
    tile = bytearray(b'\xff\0' * (112*16))
    for y in range(text.height):
        x = (112-text.width)//2
        start = 2*((y+(16-text.height)//2)*112+x)+1
        tile[start:start+2*text.width:2] = text.tobytes()[y*text.width:(y+1)*text.width]
    write_include(tree/FS/'ootfa_extra_button.inc','sFaExtraButton',tile)
    for rel,src in edits.items():
        (base/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(tree/rel,base/rel)
        (tree/rel).write_text(src)


if __name__ == '__main__':
    stage(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[1]=='restore')
