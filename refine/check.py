"""Run native logic checks on the actual C functions in the prepared Refine tree."""
from pathlib import Path
import tempfile
import subprocess
import sys

tree = Path(sys.argv[1])


def section(file, first, last):
    text = (tree/file).read_text()
    i = text.index(first)
    return text[i:text.index(last,i)]


stub = (Path(__file__).parents[1]/'qa/cheatbox.c').read_text().split('/* INSERT */')[0]
stub = stub.replace('} press;', '} press, cur;').replace('BTN_Z=512','BTN_Z=512, BTN_CLEFT=1024, BTN_CRIGHT=2048')
parts = [
    stub, (tree/'include/ootfa_settings.h').read_text().replace('#include "ultra64.h"', ''),
    (tree/'src/code/ootfa_preferences.inc').read_text(),
    section('src/overlays/misc/ovl_kaleido_scope/ootfa_cheatbox.inc',
            'static u8 sFaChoice;', 'static Gfx* Ootfa_DrawCheats'),
    section('src/code/z_parameter.c','s32 Health_ChangeBy(', 'void Health_GiveHearts('),
    '''
static PauseContext pause = { PAUSE_STATE_MAIN };
static void tick(u16 pressed, u16 held) {
    Input input = {{0},{pressed},{held}};
    assert(Ootfa_CheatInput(&pause, &input));
}
static void tap(u16 b) { tick(b,b); tick(0,0); }
static int damage(s16 change) {
    gSaveContext.save.info.playerData.healthCapacity = 320;
    gSaveContext.save.info.playerData.health = 160;
    Health_ChangeBy(NULL,change);
    return 160 - gSaveContext.save.info.playerData.health;
}
int main(void) {
    tap(BTN_L);
    tap(BTN_CRIGHT);
    assert(sFaQuickTab == 4 && Ootfa_PanelRows() == FA_ASSIST_COUNT);
    for (int i=0; i<FA_ASSIST_COUNT; ++i) {
        assert(sFaChoice == i);
        tap(BTN_DLEFT);
        assert(gFaAssist[i]==sFaExtraCount[i]-1);
        tap(BTN_A);
        assert(gFaAssist[i]==0);
        tap(BTN_A);
        tap(BTN_DDOWN);
    }
    tap(BTN_DDOWN);
    tap(BTN_CRIGHT);
    assert(sFaQuickTab == 3 && !sFaChoice);
    tap(BTN_CLEFT);
    assert(sFaQuickTab == 4 && sFaChoice == 1);
    for (int i=0;i<FA_RESET_TIME-1;i++) tick(i?0:BTN_R,BTN_R);
    tick(0,0);
    for (int i=0;i<FA_ASSIST_COUNT;i++) assert(gFaAssist[i]==1);
    for (int i=0;i<FA_RESET_TIME;i++) tick(i?0:BTN_R,BTN_R);
    for (int i=0;i<FA_ASSIST_COUNT;i++) assert(!gFaAssist[i]);
    tick(0,0);
    assert(damage(-4)==4);
    for (int mode=1;mode<=3;mode++) {
        gFaAssist[FA_DAMAGE]=mode;
        assert(damage(8)==-8);
        assert(damage(-4)==(mode==1?2:mode==2?8:16));
        assert(damage(-32768)==160);
        gOotfaOptions |= FA_HARD;
        assert(damage(-4)==(mode==1?2:mode==2?8:16));
    }
    gOotfaCheats=FA_LIFE;
    assert(!damage(-12));
    puts("Assist tab, row recall, reset boundary, damage scaling, health and saturation OK");
}
''']
with tempfile.TemporaryDirectory() as work:
    exe = Path(work)/'unit'
    subprocess.run(['cc','-xc','-std=c99','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                    '-','-o',exe],input='\n'.join(parts),text=True,check=True)
    subprocess.run([exe],check=True)
