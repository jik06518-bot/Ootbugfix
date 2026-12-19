"""Small opt-in changes on the pinned Atelier tree. No ROM data is checked in."""
from pathlib import Path
import shutil
import sys
from atelier.prepare import change
from menu_assets import emit
from plus_assets import font_path,i4

ROOT=Path(__file__).parent
SCOPE='src/overlays/misc/ovl_kaleido_scope/'
FILES={'state':'include/ootfa_settings.h','prefs':'src/code/ootfa_preferences.inc',
       'pause':SCOPE+'ootfa_cheatbox.inc','pages':SCOPE+'z_kaleido_scope.c',
       'wheel':'src/code/ootfa_wheel.inc','play':'src/code/z_play.c',
       'reader':'src/code/z_message.c','hud':'src/code/z_parameter.c'}

# G_SETPRIMCOLOR commands isolated to held blade geometry, including the two
# distances and intact/broken Biggoron sword. Remaster variants share topology.
NATIVE=((0x21fe8,0x27218,0x23a80,0x289a0,0x23f08,0x29398),(0x14168,0x17840))
BLADES=(NATIVE,NATIVE,NATIVE,((0xf120,0x28858,0x287b0),(0x2a208,)),
        ((0xf9e0,0x231f0,0x23148),(0x14168,)))


def state(s):
    return change(s,'extern u8 gAtPrevious;', '''extern u8 gAtPrevious;
extern u8 gFaBlade, gFaPageSpeed, gFaRead;
extern u8 gFaLastRow[6];''')


def prefs(s):
    s=change(s,'u8 gFaAssist[FA_ASSIST_COUNT];','''u8 gFaAssist[FA_ASSIST_COUNT];
u8 gFaBlade, gFaPageSpeed, gFaRead;
u8 gFaLastRow[6];''')
    return change(s,'    if (sFaTemporary) {','''    gFaBlade = gFaPageSpeed = gFaRead = 0;
    for (i=0; i<6; i++) gFaLastRow[i]=0;
    if (sFaTemporary) {''')


def pause(s):
    s=change(s,'#define FA_PAGES 5','#define FA_PAGES 6')
    s=change(s,'static u8 sFaLastRow[FA_PAGES];','#include "ootfa_live.inc"')
    s=s.replace('sFaLastRow','gFaLastRow')
    s=change(s,'    if (sFaQuickTab == 4) return','    if (sFaQuickTab == 5) return FA_LIVE_ROWS;\n    if (sFaQuickTab == 4) return')
    s=change(s,'        sFaChoice = 0;','        sFaChoice = gFaLastRow[0];')
    s=change(s,'        gOotfaBoxOpen = false;\n    } else if (press &','        gFaLastRow[sFaQuickTab] = sFaChoice;\n        gOotfaBoxOpen = false;\n    } else if (press &')
    s=change(s,'            Ootfa_RestoreOptions();','''            Ootfa_RestoreOptions();
            gAt[AT_PAD] = gAt[AT_CHEATS] = gAt[AT_RUN] = gAt[AT_JUMP] = gAtMuted = 0;''')
    s=change(s,'        if (sFaQuickTab == 4) {\n            s32 n','''        if (sFaQuickTab == 5) {
            Fa_Change(sFaChoice, press & BTN_DLEFT);
        } else if (sFaQuickTab == 4) {
            s32 n''')
    s=change(s,'236 - 50*i, active ? 37 : 38, 40','244 - 41*i, active ? 37 : 38, 32')
    s=change(s,'t = &sFaCheatTitle[sFaQuickTab ? sFaQuickTab + 1 : 0];',
             't = sFaQuickTab == 5 ? sFaLiveTitle : &sFaCheatTitle[sFaQuickTab ? sFaQuickTab + 1 : 0];')
    s=change(s,'        if (sFaQuickTab == 4) {\n            value','''        if (sFaQuickTab == 5) {
            value = *Fa_Value(i);
            t = &sFaLiveRow[i];
            gfx = Ootfa_Label(gfx,t,271-t->ink,51+18*i,0xFFFFFF);
            t = i==0 ? &sFaCheatValues[value ? 21+value : 2] :
                i==1 ? &sFaFlip[value] : &sFaCheatValues[value];
            gfx = Ootfa_Label(gfx,t,94-t->ink/2,51+18*i,
                              sFaChoice==i ? gold : value ? 0x83FFBF : 0xC8DDEC);
            continue;
        }
        if (sFaQuickTab == 4) {
            value''')
    return change(s,'    if (sFaQuickTab >= 3) {','''    if (sFaQuickTab == 5) {
        t = &sFaLiveHint[sFaChoice];
        gfx = Ootfa_Label(gfx,t,160-t->ink/2,185,0xB9F5FF);
    } else if (sFaQuickTab >= 3) {''')


def pages(s):
    # Reuse every native increment and end condition. Never accelerate the
    # save / equipment / opening animations or the manual frame debugger.
    a=s.index('                case PAUSE_MAIN_STATE_SWITCHING_PAGE:')
    b=s.index('                case PAUSE_MAIN_STATE_SONG_PLAYBACK:',a)
    if s[a:b].count('KaleidoScope_UpdatePageSwitch(')!=2: raise ValueError('Pause logic drift')
    s=s[:a]+'''                case PAUSE_MAIN_STATE_SWITCHING_PAGE: {
                    s32 steps = gFaPageSpeed == 2 ? PAGE_SWITCH_NSTEPS : gFaPageSpeed == 1 ? 4 : 2;
                    if (R_PAUSE_PAGE_SWITCH_FRAME_ADVANCE_ON) steps = 1;
                    while (steps-- > 0 && pauseCtx->mainState == PAUSE_MAIN_STATE_SWITCHING_PAGE) {
                        KaleidoScope_UpdatePageSwitch(play, &play->state.input[0]);
                    }
                    break;
                }

'''+s[b:]
    marker='gDPSetPrimColor(POLY_OPA_DISP++, 0, 0, sLRSelectedPrimR, sLRSelectedPrimG, sLRSelectedPrimB, sLRSelectedPrimA);'
    if s.count(marker)!=2: raise ValueError('Expected two page arrows')
    s=s.replace(marker,'''gDPSetPrimColor(POLY_OPA_DISP++, 0, 0, gFaAssist[FA_QUIET] ? 255 : sLRSelectedPrimR,
                        gFaAssist[FA_QUIET] ? 217 : sLRSelectedPrimG,
                        gFaAssist[FA_QUIET] ? 115 : sLRSelectedPrimB, sLRSelectedPrimA);''')
    return s


def hud(s):
    return change(s,'if (!sCUpInvisible) {','if (gFaAssist[FA_QUIET] || !sCUpInvisible) {')


def reader(s):
    # B can fill this page, but cannot carry a skip into the next page.
    s=change(s, '                    sTextboxSkipped = true;',
             '                    sTextboxSkipped = !Fa_Reading(play);')
    a=s.index('u8 Message_ShouldAdvance(PlayState* play) {')
    b=s.index('\n/**',a)
    orig=s[a:b]
    marker='    Input* input = &play->state.input[0];'
    if orig.count(marker)!=2: raise ValueError('Advance functions changed')
    body=orig.replace(marker,marker+'''
    if (Fa_Reading(play) && !CHECK_BTN_ALL(input->press.button, BTN_A)) return false;''')
    return s[:a]+'#include "ootfa_read.inc"\n'+body+s[b:]


def play(s):
    s=change(s,'#include "ootfa_wheel.inc"','#include "ootfa_wheel.inc"\n#include "ootfa_blade.inc"')
    s=change(s,'    sWheelHold = 0;','    sWheelHold = sFaUndo = sAtL = sAtNotice = 0;')
    return change(s,'        Fa_SwordTrail(this);','        Fa_SwordTrail(this);\n        Fa_Blade(this);')


def wheel(s):
    s=change(s,'    if (sWheelPage == 1) return spells[i];','''    // Offer the other age's three restricted tools in place of repeats.
    if (sWheelPage == 1) {
        if (i>=5) return tools[LINK_IS_ADULT][i==5 ? 0 : i==6 ? 1 : 5];
        return spells[i];
    }''')
    s=change(s,'static u8 Wheel_Item(PlayState* play, s32 slot) {','''static s32 Fa_WrongAge(s32 slot) {
    return LINK_IS_ADULT ? slot==SLOT_SLINGSHOT || slot==SLOT_BOOMERANG || slot==SLOT_DEKU_STICK ||
                           slot==SLOT_TRADE_CHILD :
                           slot==SLOT_BOW || slot==SLOT_HOOKSHOT || slot==SLOT_HAMMER || slot==SLOT_TRADE_ADULT;
}

static u8 Wheel_Item(PlayState* play, s32 slot) {''')
    s=change(s,'    if (id > ITEM_CLAIM_CHECK || id == ITEM_SOLD_OUT) return ITEM_NONE;',
             '    if (id > ITEM_CLAIM_CHECK || id == ITEM_SOLD_OUT || Fa_WrongAge(slot)) return ITEM_NONE;')
    s=change(s,'// One DMA per occupied slot', '#include "ootfa_undo.inc"\n#include "ootfa_wheel_more.inc"\n\n// One DMA per occupied slot')
    s=change(s,'        Wheel_Equip(play);','        Fa_Commit(play);')
    s=change(s,'    } else if (pressed & BTN_A) {','''    } else if ((pressed & BTN_Z) && Fa_CanUndo()) {
        Fa_RestoreLayout(play);
        sWheelHold = 0;
    } else if (pressed & BTN_A) {''')
    s=change(s,'if (sWheelBlocked[sWheelPick]) label = 0;', 'if (sWheelBlocked[sWheelPick]) label = Fa_WrongAge(slot) ? 1 : 0;')
    s=change(s,'static Gfx* Wheel_Info(Gfx* g) {','''static s32 Fa_PadMark(void) {
    s32 i, pad = 0;
    if (!gAt[AT_PAD] || sWheelClear || sWheelPick < 0 ||
        sWheelItems[sWheelPick] == ITEM_NONE || sWheelBlocked[sWheelPick]) return 0;
    for (i=0; i<3; ++i) {
        if (gAtPad[i] == Wheel_Slot(sWheelPick)+1) pad |= 1<<i;
    }
    return pad;
}

static Gfx* Wheel_Info(Gfx* g) {
    s32 pad = Fa_PadMark();''')
    s=change(s,'    if (label >= 0) {','''    if (Fa_CanUndo()) {
        t = &sFaWheelExtra[0];
        g = Ootfa_Label(g,t,47-t->ink/2,105,0xFFDE91);
    }
    if (pad) {
        t = &sFaWheelExtra[pad];
        g = Ootfa_Label(g,t,47-t->ink/2,125,0xABF4DF);
    }
    if (label >= 0) {''')
    return change(s,'    g = Ootfa_Box(g, 50, 201, 220, 24, 0x102331);','''    if (Fa_CanUndo() || Fa_PadMark()) g = Ootfa_Box(g, 10, 89, 72, 47, 0x102331);
    g = Ootfa_Box(g, 50, 201, 220, 24, 0x102331);''')


def assets(tree,ref):
    folder=tree/'src/code'
    p=tree/SCOPE
    for src,dst in [('blade',folder/'ootfa_blade.inc'),('read',folder/'ootfa_read.inc'),
                    ('wheel',folder/'ootfa_undo.inc'),('panel',p/'ootfa_live.inc')]:
        shutil.copyfile(ROOT/(src+'.inc'),dst)
    with (folder/'ootfa_blades.inc').open('w') as f:
        f.write('static const u16 sFaBladeOffsets[5][2][7] = {\n')
        for models in BLADES:
            f.write('{'+','.join('{'+','.join(str(k//8) for k in group)+',0}' for group in models)+'},\n')
        f.write('};\n')
    font=font_path(ref)
    emit(p/'ootfa_polish_labels.inc',font,i4,[
        ('LiveTitle',['کنترل و خواندن'],115,15),
        ('LiveRow',['رنگ تیغه','ورق زدن منو','مطالعهٔ آرام','سه جهت دی‌پد','کلید چیت‌ها','دویدن','پرش'],130,14),
        ('Flip',['عادی','کوتاه','فوری'],84,14),
        ('LiveHint',['رنگ تیغه جدا از رد ضربه است','سرعت جابه‌جایی صفحه‌های توقف','صفحهٔ گفت‌وگوی عادی فقط با A جلو می‌رود',
                     'در چرخ، جهت را بزن و با A ثبت کن','با جهت بالا چیت‌های انتخابی را قطع و وصل کن',
                     'برای دویدن هنگام حرکت L را نگه دار','برای پرش روی زمین L را کوتاه بزن'],228,13)])
    emit(folder/'ootfa_wheel_more.inc',font,i4,[('WheelExtra',
        ['برگردان Z','D چپ','D پایین','D چپ پایین','D راست','D چپ راست','D پایین راست','D هر سه'],66,12)])


def stage(tree,ref,restore=False):
    base=tree/'.polish-base'
    for key,rel in FILES.items():
        prev=base/rel
        dest=tree/rel
        if restore:
            shutil.copyfile(prev,dest)
        else:
            prev.parent.mkdir(parents=True,exist_ok=True)
            if prev.exists(): raise ValueError('Already installed')
            shutil.copyfile(dest,prev)
            dest.write_text(globals()[key](prev.read_text()))
    if restore: shutil.rmtree(base)
    else: assets(tree,ref)


if __name__=='__main__':
    stage(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1]=='restore')
