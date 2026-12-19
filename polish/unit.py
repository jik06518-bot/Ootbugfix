"""Exercise the same C predicates used by the ROM, including rejected undo paths."""
from pathlib import Path
import tempfile
import subprocess
from .prepare import ROOT, reader, pages, wheel, SCOPE


def host(tree):
    text=reader((tree/'src/code/z_message.c').read_text())
    message=text[text.index('u8 Message_ShouldAdvance(PlayState* play)'):text.index('\n/**',text.index('u8 Message_ShouldAdvance(PlayState* play)'))]
    scope=pages((tree/SCOPE/'z_kaleido_scope.c').read_text())
    branch=scope[scope.index('case PAUSE_MAIN_STATE_SWITCHING_PAGE:'):scope.index('case PAUSE_MAIN_STATE_SONG_PLAYBACK:',scope.index('case PAUSE_MAIN_STATE_SWITCHING_PAGE:'))]
    radial=wheel((tree/'src/code/ootfa_wheel.inc').read_text())
    age=radial[radial.index('static s32 Fa_WrongAge'):radial.index('static u8 Wheel_Item')]
    panel=(ROOT/'panel.inc').read_text().split('\n',1)[1]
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
u8 gFaPageSpeed;
int R_PAUSE_PAGE_SWITCH_FRAME_ADVANCE_ON,calls;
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
enum { SLOT_SLINGSHOT, SLOT_BOOMERANG, SLOT_DEKU_STICK, SLOT_TRADE_CHILD, SLOT_BOW,
       SLOT_HOOKSHOT, SLOT_HAMMER, SLOT_TRADE_ADULT, SLOT_BOMB };
enum { AT_PAD, AT_CHEATS, AT_RUN, AT_JUMP, FA_TAP=0 };
static u8 gFaBlade,gAt[4],gAtMuted,gFaAssist[1];
''' + age + panel + r'''
static void check_controls(void) {
    for (adult=0; adult<2; adult++) {
        for (int i=0; i<=SLOT_BOMB; i++) {
            assert(Fa_WrongAge(i)==(adult ? i<=SLOT_TRADE_CHILD : i>=SLOT_BOW && i<=SLOT_TRADE_ADULT));
        }
    }
    adult=0;
    for (int i=0;i<FA_LIVE_ROWS;i++) {
        u8* value=Fa_Value(i);
        assert(!*value);
        Fa_Change(i,1);
        assert(*value==(i==0 ? 3 : i==1 ? 2 : 1));
        if (i==3) assert(gFaAssist[FA_TAP] && gAt[AT_PAD]);
        if (i==4) gAtMuted=1;
        Fa_Change(i,0);
        assert(!*value && !gAtMuted);
    }
}
int main(void){
    check_controls();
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
    p.msgCtx.msgMode=MSGMODE_TEXT_AWAIT_INPUT;
    p.transitionMode=1; assert(Message_ShouldAdvance(&p)); p.transitionMode=0;
    sTextIsCredits=1; assert(Message_ShouldAdvance(&p)); sTextIsCredits=0;
    p.msgCtx.textBoxType=3; assert(Message_ShouldAdvance(&p)); p.msgCtx.textBoxType=0;
    gSaveContext.minigameState=1; assert(Message_ShouldAdvance(&p)); gSaveContext.minigameState=0;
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
    print('Age and control options, guarded C and pad undo, reading exclusions, native 8/4/1 page updates OK')


if __name__=='__main__':
    import sys
    host(Path(sys.argv[1]))
