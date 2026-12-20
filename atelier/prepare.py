"""Generate only our additional inputs in a prepared Refine tree."""
from pathlib import Path
import shutil
import sys
from menu_assets import emit
from plus_assets import font_path, i4
from refine.assets import make

here = Path(__file__).parent
paths = dict(parameter='src/code/z_parameter.c',state='include/ootfa_settings.h',play='src/code/z_play.c',
             wheel='src/code/ootfa_wheel.inc',
             player='src/overlays/actors/ovl_player_actor/z_player.c',
             files='src/overlays/gamestates/ovl_file_choose/z_file_choose.c')


def change(s, old, new):
    if s.count(old)!=1: raise ValueError('Expected one match for '+old[:90])
    return s.replace(old,new)


def replace_wheel(s):
    s = change(s,'static u8 sWheelClear;', 'static u8 sWheelClear, sAtPadTarget;')
    a,b=s.index('    static const u8 pouch'),s.index('static u8 Wheel_Item')
    s=s[:a]+'''    static const u8 spells[] = { SLOT_DINS_FIRE, SLOT_FARORES_WIND, SLOT_NAYRUS_LOVE,
        SLOT_LENS_OF_TRUTH, SLOT_OCARINA, SLOT_DEKU_NUT, SLOT_BOMB, SLOT_BOMBCHU };
    static const u8 pouch[] = { SLOT_BOTTLE_1, SLOT_BOTTLE_2, SLOT_BOTTLE_3, SLOT_BOTTLE_4,
        SLOT_TRADE_ADULT, SLOT_OCARINA, SLOT_DEKU_NUT, SLOT_BOMB };
    if (!sWheelPage) return tools[!LINK_IS_ADULT][i];
    if (sWheelPage == 1) return spells[i];
    return i == 4 && !LINK_IS_ADULT ? SLOT_TRADE_CHILD : pouch[i];
}

''' +s[b:]
    s=change(s,'    if (sWheelClear) {','''    if (sAtPadTarget) {
        if (!sWheelClear && (sWheelPick < 0 || sWheelItems[sWheelPick] == ITEM_NONE ||
            Wheel_Item(play, Wheel_Slot(sWheelPick)) != sWheelItems[sWheelPick])) return;
        gAtPad[sWheelButton-1] = sWheelClear ? 0 : Wheel_Slot(sWheelPick)+1;
        SFX_PLAY_CENTERED(NA_SE_SY_DECIDE);
        return;
    }
    if (sWheelClear) {''')
    s=change(s,'return FA_ENABLED(FA_SHORTCUTS) && gSaveContext.gameMode','return gSaveContext.gameMode')
    s=change(s, 'PLAYER_STATE1_27 | PLAYER_STATE1_SHIELDING |', 'PLAYER_STATE1_27 |')
    a,b=s.index('// Tap L'),s.index('static Gfx* Wheel_Text')
    s=s[:a]+(here/'control.inc').read_text()+'\n'+s[b:]
    s=change(s,'&sFaWheelInfo[8]', '&sFaWheelInfo[sAtPadTarget ? 8 : 9]')
    s=change(s,'g = Wheel_Text(g, sWheelPage, 160, 96, 0xFFDC82);','''if (sWheelPage == 1) g = Ootfa_Label(g,&sFaWheelInfo[10],160-sFaWheelInfo[10].ink/2,96,0xFFDC82);
    else g = Wheel_Text(g, sWheelPage ? 1 : 0, 160, 96, 0xFFDC82);''')
    s=change(s,'g = Wheel_Text(g, 10, 252, 214, 0xFFDC82);','g = Ootfa_Label(g, &sFaWheelInfo[15], 249, 214, 0xFFDC82);')
    s=change(s,'g = Wheel_Text(g, 12, 193, 214, 0xFFDC82);','g = Ootfa_Label(g, &sFaWheelInfo[gAt[AT_PAD]?11:12], 184, 214, 0xFFDC82);')
    return s


def parameter(s):
    marker='void Inventory_UpdateBottleItem(PlayState* play, u8 item, u8 button) {'
    return change(s,marker,marker+'\n'+(here/'bottle.inc').read_text())


def player(s):
    s=change(s,'if (FA_CHEAT(FA_RUN)) {','if (FA_CHEAT(FA_RUN) || gAtSprint) {')
    s=change(s,'static u16 sItemButtons[] = { BTN_B, BTN_CLEFT, BTN_CDOWN, BTN_CRIGHT };',
             'static u16 sItemButtons[] = { BTN_B, BTN_CLEFT, BTN_CDOWN, BTN_CRIGHT, BTN_DLEFT, BTN_DDOWN, BTN_DRIGHT };')
    tag='s32 Player_GetItemOnButton(PlayState* play, s32 index) {'
    s=change(s,tag,(here/'pad.inc').read_text()+'\n'+tag)
    s=change(s,'if (index >= 4) {\n        return ITEM_NONE;',"""if (index >= 4) {
        if (play->bombchuBowlingStatus || play->shootingGalleryStatus) return ITEM_NONE;
        return Atelier_PadItem(play, index-4);""")
    s=change(s,'!Player_ItemIsInUse(this, C_BTN_ITEM(2))) {',
             '!Player_ItemIsInUse(this, C_BTN_ITEM(2)) && !Atelier_PadHeld(play, this)) {')
    s=change(s,'!Player_ItemIsItemAction(C_BTN_ITEM(2), maskItemAction)) {',"""!Player_ItemIsItemAction(C_BTN_ITEM(2), maskItemAction) &&
            !Player_ItemIsItemAction(Atelier_PadItem(play,0), maskItemAction) &&
            !Player_ItemIsItemAction(Atelier_PadItem(play,1), maskItemAction) &&
            !Player_ItemIsItemAction(Atelier_PadItem(play,2), maskItemAction)) {""")
    s=change(s,'            this->heldItemButton = i;',"""            if (i >= 4) {
                s32 slot = gAtPad[i-4]-1;
                this->heldItemButton = slot >= SLOT_BOTTLE_1 && slot <= SLOT_BOTTLE_4 ? 4+slot-SLOT_BOTTLE_1 : 0;
            } else this->heldItemButton = i;""")
    s=change(s,'    if (!FA_ENABLED(FA_SHORTCUTS) || input->cur.button != pressed ||',"""    if (gAt[AT_PAD] && ((pressed == BTN_DLEFT && gAtPad[0]) ||
        (pressed == BTN_DDOWN && gAtPad[1]) || (pressed == BTN_DRIGHT && gAtPad[2]))) return;
    if (!FA_ENABLED(FA_SHORTCUTS) || input->cur.button != pressed ||""")
    return change(s,'    Ootfa_QuickBoots(this, play, &input);','''    if (gAtJump && this == GET_PLAYER(play) && !this->meleeWeaponState && !this->heldActor &&
        (this->actionFunc == Player_Action_Idle || this->actionFunc == Player_Action_80842180) &&
        !Player_IsZTargeting(this) && this->currentBoots != PLAYER_BOOTS_IRON &&
        !(this->stateFlags1 & PLAYER_STATE1_18) && (this->actor.bgCheckFlags & BGCHECKFLAG_GROUND)) {
        // At rest the normal ledge path deliberately uses a tiny step-off impulse.
        // Use the same aerial action and a bounded fraction of the running impulse.
        if (this->speedXZ > 4.0f) {
            func_8083A4A8(this, play);
        } else {
            func_80838940(this, &gPlayerAnim_link_normal_jump, IREG(67)*0.0085f, play, NA_SE_VO_LI_AUTO_JUMP);
            this->av2.actionVar2 = 1;
        }
        gAtJump = 0;
    }
    Ootfa_QuickBoots(this, play, &input);''')


def play(s):
    s=change(s,'#include "ootfa_wheel.inc"','''#include "ootfa_wheel.inc"
#include "ootfa_atelier.inc"

u8 Atelier_Tool(PlayState* play, s32 slot) {
    if (slot < 0 || slot >= 24 || gSaveContext.gameMode != GAMEMODE_NORMAL ||
        play->shootingGalleryStatus || play->bombchuBowlingStatus || gSaveContext.minigameState == 1 ||
        play->transitionTrigger || play->transitionMode || play->csCtx.state != CS_STATE_IDLE ||
        IS_PAUSED(&play->pauseCtx) || GET_PLAYER(play)->rideActor ||
        (slot == SLOT_TRADE_ADULT && !LINK_IS_ADULT) || (slot == SLOT_TRADE_CHILD && LINK_IS_ADULT) ||
        ((slot == SLOT_BOW || slot == SLOT_HOOKSHOT || slot == SLOT_HAMMER) && !LINK_IS_ADULT) ||
        ((slot == SLOT_SLINGSHOT || slot == SLOT_BOOMERANG || slot == SLOT_DEKU_STICK) && LINK_IS_ADULT)) return ITEM_NONE;
    return Wheel_Item(play, slot);
}''')
    s=change(s,'if (!Wheel_Input(this)) {','''if (!(gSaveContext.gameMode == GAMEMODE_TITLE_SCREEN && Atelier_Input(&this->state.input[0],0)) &&
            !Wheel_Input(this)) {''')
    s=change(s,'            Interface_Draw(this);',"""            Interface_Draw(this);
            if (sAtNotice && !IS_PAUSED(&this->pauseCtx)) {
                Gfx* g;
                const FaLabel* t = &sFaWheelInfo[gAtMuted ? 13 : 14];
                OPEN_DISPS(this->state.gfxCtx, __FILE__, __LINE__);
                g = Gfx_SetupDL_39(OVERLAY_DISP);
                gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
                g = Ootfa_Box(g, 108, 40, 104, 22, 0x102C3F);
                gDPPipeSync(g++);
                gDPSetCombineLERP(g++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
                OVERLAY_DISP = Atelier_Center(g,t,160,51,gAtMuted?0xFFBE8C:0x8CFFD1);
                CLOSE_DISPS(this->state.gfxCtx, __FILE__, __LINE__);
            }""")
    return change(s,'    Play_Draw(this);\n\n    PLAY_LOG(4587);','''    Play_Draw(this);
    if (gSaveContext.gameMode == GAMEMODE_TITLE_SCREEN) {
        OPEN_DISPS(this->state.gfxCtx, __FILE__, __LINE__);
        OVERLAY_DISP = Atelier_Draw(OVERLAY_DISP, 0);
        CLOSE_DISPS(this->state.gfxCtx, __FILE__, __LINE__);
    }
    PLAY_LOG(4587);''')


def files(s):
    s=change(s,'void FileSelect_LoadGame(GameState* thisx) {','''#include "ootfa_settings.h"
#include "ootfa_banks.inc"
s32 Atelier_Input(Input* input, s32 options);
Gfx* Atelier_Draw(Gfx* g, s32 options);

void FileSelect_LoadGame(GameState* thisx) {''')
    s=change(s,'        SET_NEXT_GAMESTATE(&this->state, Play_Init, PlayState);','''        Atelier_Apply();
        SET_NEXT_GAMESTATE(&this->state, Play_Init, PlayState);''')
    s=change(s,'    sFileSelectUpdateFuncs[this->menuMode](&this->state);','''    if (!(this->menuMode == FS_MENU_MODE_CONFIG &&
          (this->configMode == CM_MAIN_MENU || this->configMode == CM_OPTIONS_MENU) &&
          Atelier_Input(input, this->configMode == CM_OPTIONS_MENU))) {
        sFileSelectUpdateFuncs[this->menuMode](&this->state);
    }''')
    return change(s,'    CLOSE_DISPS(this->state.gfxCtx, "../z_file_choose.c", 3035);','''    if (this->menuMode == FS_MENU_MODE_CONFIG &&
        (this->configMode == CM_MAIN_MENU || this->configMode == CM_OPTIONS_MENU)) {
        POLY_OPA_DISP = Atelier_Draw(POLY_OPA_DISP, this->configMode == CM_OPTIONS_MENU);
    }
    CLOSE_DISPS(this->state.gfxCtx, "../z_file_choose.c", 3035);''')


def state(s):
    return change(s, '#define FA_CHEAT(flag) ((gOotfaCheats & (flag)) != 0)',
                  (here/'state.h').read_text()+'#define FA_CHEAT(flag) (!gAtMuted && (gOotfaCheats & (flag)) != 0)')


def install(tree, ref, clean):
    for name, rel in paths.items():
        src=(clean/rel).read_text()
        result=globals()[name if name!='wheel' else 'replace_wheel'](src)
        target=tree/rel
        if target.read_text()!=result: target.write_text(result)
    code=tree/'src/code'
    shutil.copyfile(here/'panel.inc',code/'ootfa_atelier.inc')
    shutil.copyfile(here/'banks.inc',(tree/paths['files']).with_name('ootfa_banks.inc'))
    make(tree,ref,atelier=True)
    emit(code/'ootfa_atlas.inc',font_path(ref),i4,atlas_groups())


def atlas_groups():
    return [
        ('AtHelp',['راهنما و ظاهر   L','راهنما و ظاهر   Z','صفحه L و R      تغییر A      بازگشت B'],244,14),
        ('AtTab',['ظاهر','کنترل','راهنما','نکته‌ها'],58,14),
        ('AtRow',['مدل لینک','رنگ لباس','رد شمشیر','شخصیت‌ها و ایپونا','بافت محیط','چرخ ابزار','سه جهت دی‌پد','کلید چیت‌ها','دویدن','پرش'],124,14),
        ('AtValue',['خاموش','روشن','کلاسیک N64','بازسازی N64','اصلاح‌شده','نسخهٔ 3DS','ماسک ماجورا','اصلی','مشکی','سفید','بنفش','فیروزه‌ای','طلایی','سرخابی','اصلی','یخی','آتشین','سبز'],102,14),
        ('AtInfo',['چرخ ابزار با فشار هم‌زمان L و R','تغییر دسته با L یا R پس از رها کردن','با آنالوگ انتخاب کن و جهت دی‌پد یا C را بزن','برای ثبت A و برای لغو B را بزن','برای پاک کردن میان‌بر، C بالا و سپس A',
                   'چیت باکس در توقف با L باز می‌شود','دی‌پد بالا برای قطع و وصل چیت‌ها','ضربه به L برای پرش و نگه داشتن برای دویدن','با فعال شدن این دو، نقشه با Z و جهت بالا','تنظیمات تا خروج از بازی فعال می‌مانند'],248,13)
    ]


def stage(tree,ref,restore=False):
    originals=tree/'.atelier-base'
    for rel in paths.values():
        backup=originals/rel
        if restore:
            shutil.copyfile(backup,tree/rel)
        else:
            backup.parent.mkdir(parents=True,exist_ok=True)
            if backup.exists(): raise ValueError('Atelier is already installed')
            shutil.copyfile(tree/rel,backup)
    if not restore: install(tree,ref,originals)


if __name__=='__main__':
    if sys.argv[1] in ('install','restore'):
        stage(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1]=='restore')
    else:
        install(*map(Path,sys.argv[1:]))
