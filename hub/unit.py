"""Run the actual Extras input code against every file and pause setting."""
from pathlib import Path
import sys
import subprocess
from tempfile import TemporaryDirectory
from .prepare import FS, labels
from menu_assets import ROWS, VALUES


def test(tree):
    directory = tree/FS
    settings = (tree/'include/ootfa_settings.h').read_text().replace('#include "ultra64.h"', '')
    native = (directory/'ootfa_options.inc').read_text()
    native = native[native.index('static const u16 sFaFlags'):native.index('void Ootfa_OptionsInput')]
    layout = [(key,len(group)) for key,group,*_ in labels()] + [('Values',len(VALUES)),('Rows',len(ROWS))]
    arrays = '\n'.join(f'static const FaLabel sFa{key}[{size}];' for key,size in layout)
    controls = (directory/'ootfa_hub_options.inc').read_text()
    source = r'''
#include <stdint.h>
#include <stdlib.h>
#include <stdbool.h>
#include <assert.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef int s32;
typedef int FaLabel;
typedef struct { struct { u16 button; } press; } Input;
struct { u8 soundSetting, zTargetSetting; } gSaveContext;
#define SFX_PLAY_CENTERED(x) ((void)0)
#define ABS abs
enum {BTN_L=1,BTN_R=2,BTN_Z=4,BTN_START=8,BTN_B=16,BTN_A=32,
      BTN_DLEFT=64,BTN_DRIGHT=128,BTN_DUP=256,BTN_DDOWN=512};
''' + settings + r'''
u8 gAt[AT_COUNT],gAtOpen,gFaAssist[FA_ASSIST_COUNT],gOotfaTune[FA_TUNE_COUNT];
u8 gFaBlade,gFaPageSpeed,gFaRead,gOotfaView;
u16 gOotfaOptions,gOotfaCheats;
''' + arrays + native + controls + r'''
static void key(u16 button, int x, int y) {
    Input in = {{button}};
    Atelier_Input(&in,x,y);
    assert(!in.press.button);
}
int main(void) {
    int p,r,i,n,checks=0;
    Atelier_Open();
    assert(gAtOpen);
    for(p=0;p<HUB_GUIDE;p++) {
        assert(sHubPage==p && sHubRows[p]==0);
        for(r=0;r<Hub_Count(p);r++) {
            const HubSetting* t=&sHubItems[sHubStart[p]+r];
            assert(sHubRows[p]==r && Hub_Value(t)==0);
            n=t->count;
            for(i=1;i<=n;i++) {
                key(BTN_A,0,0);
                assert(Hub_Value(t)==i%n);
                if (t->values==sFaAtValue) assert(n==2);
            }
            key(0,-60,0);
            assert(Hub_Value(t)==n-1);
            key(0,60,0);
            assert(Hub_Value(t)==0);
            if(t->live==&gAt[AT_PAD]) {
                assert(gAt[AT_WHEEL]);
                key(BTN_A,0,0);
                key(BTN_DUP,0,0);
                key(BTN_A,0,0);
                assert(!gAt[AT_WHEEL] && !gAt[AT_PAD]);
                key(BTN_DDOWN,0,0);
            }
            key(0,0,-60);
            checks++;
        }
        assert(!sHubRows[p]);
        key(BTN_R,0,0);
    }
    assert(checks==49 && gOotfaOptions==0 && gOotfaView==0 && gOotfaCheats==0);
    for(i=0;i<2;i++) {
        key(BTN_A,0,0);
        key(BTN_DUP,0,0);
        key(BTN_R,0,0);
    }
    assert(!sHubPage);
    key(BTN_L,0,0);
    assert(sHubPage==11);
    key(BTN_Z,0,0);
    assert(!sHubPage);
    key(BTN_Z,0,0);
    assert(sHubPage==4);
    key(BTN_Z,0,0);
    assert(sHubPage==8);
    key(BTN_DUP,0,0);
    assert(sHubRows[8]==5);
    key(BTN_R,0,0);
    key(BTN_L,0,0);
    assert(sHubRows[8]==5);
    key(BTN_B,0,0);
    assert(!gAtOpen);
    Atelier_Open();
    key(BTN_START,0,0);
    assert(!gAtOpen);
    for(i=0;i<8;i++) {
        Hub_Change(&sHubItems[11+i],false);
        assert(gOotfaCheats == (1<<(i+1))-1);
    }
    return 0;
}
'''
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/'controls'
        subprocess.run(['cc','-std=c99','-Wall','-Werror','-Wno-unused-const-variable',
                        '-fsanitize=undefined','-fno-sanitize-recover=all','-x','c','-','-o',exe],
                       input=source,text=True,check=True)
        subprocess.run([exe],check=True)
    print('49 settings, 12 tabs, reverse and forward input, wheel dependency and cheat flags OK')


if __name__ == '__main__':
    test(Path(sys.argv[1]))
