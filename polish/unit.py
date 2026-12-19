"""Exercise the same C predicates used by the ROM, including rejected undo paths."""
from pathlib import Path
import tempfile
import subprocess
from .prepare import ROOT, reader, pages, SCOPE


def host(tree):
    text=reader((tree/'src/code/z_message.c').read_text())
    message=text[text.index('u8 Message_ShouldAdvance(PlayState* play)'):text.index('\n/**',text.index('u8 Message_ShouldAdvance(PlayState* play)'))]
    scope=pages((tree/SCOPE/'z_kaleido_scope.c').read_text())
    branch=scope[scope.index('case PAUSE_MAIN_STATE_SWITCHING_PAGE:'):scope.index('case PAUSE_MAIN_STATE_SONG_PLAYBACK:',scope.index('case PAUSE_MAIN_STATE_SWITCHING_PAGE:'))]
    source=r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
typedef uint8_t u8;
typedef int s32;
typedef struct {u8 buttonItems[4],cButtonSlots[3];} ItemEquips;
struct {struct {struct {ItemEquips equips;struct {u8 items[24];} inventory;} info;} save;
int gameMode,minigameState;} gSaveContext;
typedef struct {struct {int button;} press;} Input;
typedef struct {int textBoxType,textboxEndType,msgMode;} MessageContext;
typedef struct {struct {Input input[1];} state; MessageContext msgCtx; struct {int state;} csCtx;
int transitionTrigger,transitionMode,shootingGalleryStatus,bombchuBowlingStatus;} PlayState;
static u8 gAtPad[3],gFaRead,sTextIsCredits,adult;
#define LINK_IS_ADULT adult
#define SFX_PLAY_CENTERED(x) ((void)0)
#define CHECK_BTN_ALL(x,m) (((x)&(m))==(m))
enum {BTN_A=1,BTN_B=2,BTN_CUP=4,ITEM_NONE=255,GAMEMODE_NORMAL=0,CS_STATE_IDLE=0,TEXTBOX_TYPE_BLUE=2,
TEXTBOX_ENDTYPE_DEFAULT=0,TEXTBOX_ENDTYPE_HAS_NEXT=1,MSGMODE_TEXT_AWAIT_INPUT=5,MSGMODE_TEXT_AWAIT_NEXT,
MSGMODE_TEXT_DONE,MSGMODE_TEXT_DISPLAYING};
static void Interface_LoadItemIcon1(PlayState* p,int i){assert(i>0 && i<4);}
static int target;
static void Wheel_Equip(PlayState* p){
    if (target==1) gAtPad[0]=19;
    if (target==2) {
        gSaveContext.save.info.equips.buttonItems[2]=255;
        gSaveContext.save.info.equips.cButtonSlots[1]=255;
    }
}
''' + (ROOT/'wheel.inc').read_text() + (ROOT/'read.inc').read_text()+message+r'''
enum { PAGE_SWITCH_NSTEPS=16, PAUSE_MAIN_STATE_SWITCHING_PAGE=1 };
int gFaPageSpeed,R_PAUSE_PAGE_SWITCH_FRAME_ADVANCE_ON,calls;
typedef struct {int mainState;} Pause;
Pause state;
void KaleidoScope_UpdatePageSwitch(PlayState* play, Input* input) {
    if (++calls==16) state.mainState=0;
}
static void step(PlayState* play) {
    Pause* pauseCtx=&state;
    switch(pauseCtx->mainState) {
''' + branch + r'''
    }
}
int main(void){
    PlayState p={0};
    ItemEquips* e=&gSaveContext.save.info.equips;
    e->buttonItems[0]=60;
    e->buttonItems[2]=3;
    e->cButtonSlots[1]=3;
    target=2; Fa_Commit(&p);
    assert(Fa_CanUndo() && e->buttonItems[2]==255);
    adult=1; assert(!Fa_CanUndo()); adult=0;
    gSaveContext.save.info.inventory.items[7]=3; assert(!Fa_CanUndo());
    gSaveContext.save.info.inventory.items[7]=0;
    e->buttonItems[1]=2; assert(!Fa_CanUndo()); e->buttonItems[1]=0;
    target=0; Fa_Commit(&p); assert(Fa_CanUndo());
    Fa_RestoreLayout(&p);
    assert(!Fa_CanUndo() && e->buttonItems[0]==60 && e->buttonItems[2]==3 && e->cButtonSlots[1]==3);
    target=1; Fa_Commit(&p); assert(gAtPad[0]==19); Fa_RestoreLayout(&p); assert(!gAtPad[0]);
    p.msgCtx.msgMode=MSGMODE_TEXT_DONE;
    p.state.input[0].press.button=BTN_B;
    assert(Message_ShouldAdvance(&p));
    gFaRead=1;
    for(int i=MSGMODE_TEXT_AWAIT_INPUT;i<=MSGMODE_TEXT_DISPLAYING;i++){
        p.msgCtx.msgMode=i;
        p.state.input[0].press.button=BTN_B;
        assert(!Message_ShouldAdvance(&p) && !Message_ShouldAdvanceSilent(&p));
        p.state.input[0].press.button=BTN_CUP;
        assert(!Message_ShouldAdvance(&p));
        p.state.input[0].press.button=BTN_A;
        assert(Message_ShouldAdvance(&p) && Message_ShouldAdvanceSilent(&p));
    }
    p.state.input[0].press.button=BTN_B;
    p.csCtx.state=1; assert(Message_ShouldAdvance(&p)); p.csCtx.state=0;
    p.msgCtx.textboxEndType=3; assert(Message_ShouldAdvance(&p)); p.msgCtx.textboxEndType=0;
    p.msgCtx.msgMode=40; assert(Message_ShouldAdvance(&p));
    for (gFaPageSpeed=0;gFaPageSpeed<3;gFaPageSpeed++) {
        state.mainState=1;calls=0;
        int n=0;
        while(state.mainState && n<17) {step(&p);n++;}
        assert(calls==16 && n==(gFaPageSpeed==0?8:gFaPageSpeed==1?4:1));
    }
    R_PAUSE_PAGE_SWITCH_FRAME_ADVANCE_ON=1;
    state.mainState=1;calls=0;step(&p);assert(calls==1);
}
'''
    with tempfile.TemporaryDirectory() as work:
        exe=Path(work)/'check'
        subprocess.run(['cc','-xc','-std=c99','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                        '-','-o',exe],input=source,text=True,check=True)
        subprocess.run([exe],check=True)
    print('Guarded C and pad undo, reading exclusions, native 8/4/1 page updates OK')


if __name__=='__main__':
    import sys
    host(Path(sys.argv[1]))
