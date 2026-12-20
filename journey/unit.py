"""Compile the installed C menu and pure progression code on the host."""
from pathlib import Path
import subprocess
import sys
import tempfile
from hub.prepare import labels
from menu_assets import ROWS, VALUES
from .labels import HELP, ROWS as MORE, VALUES as MODES
from .prepare import FS, ROOT

def test(tree):
    assert len(HELP)==68
    native=(tree/FS/'ootfa_options.inc').read_text()
    native=native[native.index('static const u16 sFaFlags'):native.index('void Ootfa_OptionsInput')]
    definitions=(tree/'include/ootfa_settings.h').read_text().replace('#include "ultra64.h"','')
    state=(tree/'include/nx_state.h').read_text()
    state=state[state.index('enum {'):state.index('extern u8 gNx[')]
    items=(tree/FS/'ootfa_hub_options.inc').read_text().replace('#include "nx_state.h"','')
    arrays=[(key,len(a)) for key,a,*_ in labels()]+[('Values',len(VALUES)),('Rows',len(ROWS)),
                                                       ('Next',len(MORE)),('Mode',len(MODES))]
    source = r'''
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <stdbool.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int s32;
typedef int FaLabel;
typedef struct { struct { u16 button; } press,cur; } Input;
struct { u8 soundSetting, zTargetSetting; } gSaveContext;
#define SFX_PLAY_CENTERED(x) ((void)0)
#define ABS abs
enum {BTN_L=1,BTN_R=2,BTN_Z=4,BTN_START=8,BTN_B=16,BTN_A=32,BTN_DLEFT=64,
      BTN_DRIGHT=128,BTN_DUP=256,BTN_DDOWN=512,BTN_CUP=1024,BTN_CDOWN=2048,
      BTN_CLEFT=4096,BTN_CRIGHT=8192};
''' + definitions + state + r'''
u8 gNx[NX_COUNT],gAt[AT_COUNT],gAtOpen,gFaAssist[FA_ASSIST_COUNT],gOotfaTune[FA_TUNE_COUNT];
u8 gFaBlade,gFaPageSpeed,gFaRead,gOotfaView=FA_VIEW_DEFAULT;
u16 gOotfaOptions=FA_DEFAULT,gOotfaCheats;
''' + ''.join('static const FaLabel sFa%s[%d];\n'%entry for entry in arrays)
    source += native+(ROOT/'layout.inc').read_text()+items+(ROOT/'progress.h').read_text()+r'''
static void press(u16 key) {
    Input in={{key},{key}};
    Atelier_Input(&in,0,0);
    assert(!in.press.button);
}
int main(void) {
    int p,r,k=0,i;
    assert(Nx_Goal(0,1)==10);
    assert(Nx_Goal(0x7FFFFF,0)==5);
    assert(Nx_Goal(0x1C1020,0)==9);
    assert(HUB_PAGES==16 && NX_COUNT==19);
    for (p=0;p<3;p++) {
        for(r=1;r<=8;r++) {
            gNx[NX_ROTATE]=r;
            for(i=0;i<8;i++) {
                int j,mask=0;
                int a=Nx_Slot(p,i),b=Nx_Slot(p,(i+3)%8);
                Nx_Layout(p,i);
                Nx_Layout(p,(i+3)%8);
                assert(Nx_Slot(p,i)==b && Nx_Slot(p,(i+3)%8)==a);
                for(j=0;j<8;j++) mask|=1<<Nx_Slot(p,j);
                assert(mask==255 && !sNxAnchor);
            }
        }
    }
    Nx_ClearLayout();
    for(i=0;i<8;i++) assert(Nx_Slot(1,i)==(i+7)%8);
    gNx[NX_ROTATE]=0;
    Atelier_Open();
    for(p=0;p<HUB_GUIDE;p++) {
        assert(sHubPage==p && sHubStart[p]==k);
        for(r=0;r<Hub_Count(p);r++,k++) {
            const HubSetting* t=&sHubItems[k];
            int init=Hub_Value(t);
            assert(sHubRows[p]==r && init==Nx_Default(t));
            for (i=0;i<t->count;i++) {
                press(BTN_A);
                assert(Hub_Value(t)==(init+i+1)%t->count);
            }
            press(BTN_DLEFT);
            assert(Hub_Value(t)==(init+t->count-1)%t->count);
            press(BTN_CDOWN);
            assert(Hub_Value(t)==init);
            if(t->live==&gAt[AT_PAD]) {
                assert(gAt[AT_WHEEL]);
                press(BTN_DUP); press(BTN_CDOWN); press(BTN_DDOWN);
            }
            press(BTN_DDOWN);
        }
        press(BTN_R);
    }
    assert(k==68 && gOotfaCheats==0 && gOotfaView==FA_VIEW_DEFAULT && gOotfaOptions==FA_DEFAULT);
    press(BTN_A); press(BTN_R); press(BTN_R);
    assert(!sHubPage);
    press(BTN_Z); press(BTN_Z); press(BTN_Z); press(BTN_DDOWN);
    press(BTN_CLEFT); press(BTN_R); press(BTN_CRIGHT);
    assert(sHubPage==12 && sHubRows[12]==1);
    press(BTN_START); assert(sNxShelf && gAtOpen);
    press(BTN_DLEFT); assert(sNxFocus==8);
    press(BTN_A); assert(sNxFocus==0);
    press(BTN_L); assert(sNxSlot==2);
    press(BTN_R); assert(!sNxSlot);
    press(BTN_B); assert(gAtOpen && !sNxShelf && sHubPage==12);
    press(BTN_B); assert(!gAtOpen);
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'test'
        subprocess.run(['cc','-std=c99','-Wall','-Werror','-Wno-unused-const-variable','-fsanitize=undefined',
                        '-fno-sanitize-recover=all','-x','c','-','-o',exe],input=source,text=True,check=True)
        subprocess.run([exe],check=True)
    print('68 settings: default values, forward, reverse, reset, favorites, 16 pages and goal checks passed')

if __name__=='__main__':
    test(Path(sys.argv[1]))
