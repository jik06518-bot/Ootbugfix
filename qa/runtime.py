"""Run enhanced C code on the host with OoTFA's minimal ABI and actual US12 tables."""
import subprocess
import sys
import tempfile
from pathlib import Path

tree, ref = [Path(p).resolve() for p in sys.argv[1:]]
fixture = (ref/'native/oot_v6a2/test_runtime.c').read_text()
header = fixture[:fixture.index('#ifdef OOTFA_V6_PIXEL_FIXTURE')]
code = tree/'src/code'
message = (code/'z_message.c').read_text()
start = message.index('f32 sFontWidths[144]')
end = message.index('};', start) + 2
header += 'typedef int8_t s8;\ntypedef float f32;\n' + message[start:end] + '\n'
header += r'''
#include "ootfa_v9_data.inc"
static void* last;
static void Message_DrawTextChar(PlayState* p, void* tex, Gfx** gfx) { last = tex; }
static void Font_LoadChar(Font* f, u8 ch, s32 n) { assert(0); }
#define DMA_REQUEST_SYNC(...) assert(0)
#include "ootfa_v9_runtime.inc"
'''
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp)/'test.c'
    exe = Path(tmp)/'check'
    src.write_text(header + Path(__file__).with_name('runtime.c').read_text())
    subprocess.run(['cc','-std=c99','-O1','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                    '-I', code, src,'-o',exe],check=True)
    subprocess.run([exe],check=True)

# Exercise the exact navigation functions with all 65 keyboard cells on both pages.
keyboard = (tree/'src/overlays/gamestates/ovl_file_choose/ootfa_name/file_select.inc').read_text()
axis = (tree/'include/ootfa_controls.h').read_text()
controls = (tree/'include/controller.h').read_text()
test = r'''
#include <assert.h>
typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef struct { int kbdX,kbdY,kbdButton,charIndex,charPage,stickAdjX,stickAdjY; } FileSelectState;
#define SFX_PLAY_CENTERED(x) ((void)0)
#define FS_KBD_BTN_NONE 99
#define FS_CHAR_PAGE_ENG 0
'''
test += '\n'.join(l for l in controls.splitlines() if l.startswith('#define BTN_D'))+'\n'
test += axis[axis.index('static s8'):axis.index('#define FA_LEFT_RIGHT')]
test += keyboard[keyboard.index('static u8 sOotfaNameKeyboardPage'):keyboard.index('static void OotfaName_DrawKeyboard')]
test += keyboard[keyboard.index('static void OotfaName_Navigate'):keyboard.index('static void OotfaName_EntryCursor')]
test += r'''
int main(void) {
    int i, d, x, y;
    assert(Ootfa_Axis(-41, 0, BTN_DLEFT, BTN_DRIGHT) == -41);
    assert(Ootfa_Axis(0, BTN_DUP, BTN_DDOWN, BTN_DUP) == 60);
    assert(Ootfa_Axis(0, BTN_DLEFT, BTN_DLEFT, BTN_DRIGHT) == -60);
    assert(Ootfa_Axis(42, BTN_DLEFT | BTN_DRIGHT, BTN_DLEFT, BTN_DRIGHT) == 0);
    for (sOotfaNameKeyboardPage=0; sOotfaNameKeyboardPage<2; ++sOotfaNameKeyboardPage) {
        for (i=0;i<67;i++) {
            if (i<65 && !OotfaName_Key(i)) continue;
            for (d=0;d<9;d++) {
                FileSelectState state = {0};
                state.kbdX = i>=65 ? i-62 : i%13;
                state.kbdY = i>=65 ? 5 : i/13;
                state.stickAdjX = ((d%3)-1)*60;
                state.stickAdjY = ((d/3)-1)*60;
                OotfaName_Navigate(&state);
                x=state.kbdX; y=state.kbdY;
                assert(y>=0 && y<=5 && x>=0 && x<13);
                if (y==5) assert(x==3 || x==4);
                else assert(state.charIndex==13*y+x && OotfaName_Key(state.charIndex));
            }
        }
    }
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'navigation'
    subprocess.run(['cc','-x','c','-std=c99','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                    '-','-o',exe],input=test,text=True,check=True)
    subprocess.run([exe],check=True)
    print('D-pad and all valid keyboard navigation transitions OK')
