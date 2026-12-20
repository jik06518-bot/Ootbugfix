from atelier.prepare import change

def camera(s):
    anchor='    sp98 = (sp98 * phi_a0) / camera->yawUpdateRateInv;'
    return change(s,anchor,anchor+'''
    if (gNx[NX_HORSE] && camera->player->rideActor && !rwData->yawTimer &&
        !EN_HORSE_CHECK_JUMPING((EnHorse*)camera->player->rideActor) &&
        gSaveContext.minigameState==0 && camera->play->csCtx.state==CS_STATE_IDLE) {
        sp98 *= gNx[NX_HORSE]==1 ? 0.75f : 1.20f;
    }''')

from .visual import wheel, water, player as model_draw

def player(s):
    s=model_draw(s)
    s=change(s,'    if (!FA_ENABLED(FA_SHORTCUTS) || input->cur.button != pressed ||', '''    if ((!FA_ENABLED(FA_SHORTCUTS) && (!gNx[NX_GEAR] || pressed==BTN_DDOWN)) ||
        input->cur.button != pressed ||''')
    s=change(s,'    if (!LINK_IS_ADULT || (pressed == BTN_DRIGHT && (this->stateFlags1 & PLAYER_STATE1_27))) return;', '''    if (gNx[NX_GEAR] && !LINK_IS_ADULT && grounded && pressed==BTN_DLEFT &&
        !play->shootingGalleryStatus && !play->bombchuBowlingStatus &&
        !(this->stateFlags1 & (PLAYER_STATE1_23 | PLAYER_STATE1_27))) {
        u8 mask = gSaveContext.save.info.inventory.items[SLOT_TRADE_CHILD];
        if (mask>=ITEM_MASK_KEATON && mask<=ITEM_MASK_TRUTH &&
            !play->interfaceCtx.restrictions.tradeItems) Player_UseItem(play,this,mask);
        return;
    }
    if (!LINK_IS_ADULT || (pressed == BTN_DRIGHT && (this->stateFlags1 & PLAYER_STATE1_27))) return;''')
    # Preserve the native aerial action. Buffer only a fresh sword input for a few frames.
    s=change(s,'s32 func_8083BBA0(Player* this, PlayState* play) {', '''static u32 sNxJumpFrame;
static PlayState* sNxJumpPlay;
s32 func_8083BBA0(Player* this, PlayState* play) {
    if (gNx[NX_ATTACK] && sNxJumpPlay==play && this==GET_PLAYER(play) &&
        play->gameplayFrames-sNxJumpFrame<9 && CHECK_BTN_ALL(sControlInput->press.button,BTN_B) &&
        (Player_GetMeleeWeaponHeld(this)!=0) && !this->heldActor && !this->meleeWeaponState &&
        !(this->stateFlags1 & (PLAYER_STATE1_SHIELDING|PLAYER_STATE1_CARRYING_ACTOR)) &&
        !play->transitionTrigger && play->csCtx.state==CS_STATE_IDLE && sFloorType!=FLOOR_TYPE_7) {
        sNxJumpPlay=NULL;
        func_8083BA90(play,this,PLAYER_MWA_JUMPSLASH_START,3.0f,
                      this->actor.velocity.y>0.0f ? this->actor.velocity.y : 0.0f);
        return 1;
    }''')
    return change(s,'        gAtJump = 0;', '''        sNxJumpPlay=gNx[NX_ATTACK]?play:NULL;
        sNxJumpFrame=play->gameplayFrames;
        gAtJump = 0;''')

def hud(s):
    fields='aAlpha bAlpha cLeftAlpha cDownAlpha cRightAlpha healthAlpha magicAlpha minimapAlpha'.split()
    a=s.index('void Interface_Draw(PlayState* play) {')
    s=s[:a]+'#include "nx_hud.inc"\n'+s[a:]
    s=change(s,'    u16 savedB, savedLeft, savedDown, savedRight;', '''    u16 savedB, savedLeft, savedDown, savedRight;
    u16 orig[8];
    s32 opacity=Nx_Hud(play,player);
'''+''.join(f'    NX_ALPHA({name},{i});\n' for i,name in enumerate(fields)))
    a=s.index('    CLOSE_DISPS(',s.index('void Interface_Draw(PlayState* play)'))
    s=s[:a]+'''    if (opacity) {
'''+''.join(f'        interfaceCtx->{name}=orig[{i}];\n' for i,name in enumerate(fields))+'    }\n'+s[a:]
    anchor='    gSPTextureRectangle(OVERLAY_DISP++, R_ITEM_ICON_X(button) << 2, R_ITEM_ICON_Y(button) << 2,'
    return change(s,anchor,'''    if (gNx[NX_SCALE]) {
        s32 diff = gNx[NX_SCALE]==1 ? -4 : 2;
        s32 size = R_ITEM_ICON_WIDTH(button)+diff;
        s32 x = R_ITEM_ICON_X(button)-diff/2;
        s32 y = R_ITEM_ICON_Y(button)-diff/2;
        gSPTextureRectangle(OVERLAY_DISP++,x*4,y*4,(x+size)*4,(y+size)*4,G_TX_RENDERTILE,0,0,
                            (32*1024)/size,(32*1024)/size);
    } else {
'''+anchor).replace('R_ITEM_ICON_DD(button) << 1, R_ITEM_ICON_DD(button) << 1);',
'R_ITEM_ICON_DD(button) << 1, R_ITEM_ICON_DD(button) << 1);\n    }',1)

def shop(s):
    start='void EnOssan_DrawCursor(PlayState* play, EnOssan* this, f32 x, f32 y, f32 z, u8 drawCursor) {'
    s=change(s,start,'#include "nx_shop.inc"\n'+start)
    return change(s,'    if (drawCursor != 0) {\n        Gfx_SetupDL_39Overlay', '''    if (drawCursor != 0) {
        if (gNx[NX_SHOP]) OVERLAY_DISP=Nx_Shop(this,OVERLAY_DISP);
        Gfx_SetupDL_39Overlay''')

def weather(s):
    a=s.index('void Environment_DrawRain(PlayState* play, View* view, GraphicsContext* gfxCtx) {')
    b=s.index('\n}',a)
    block=s[a:b].replace('i < play->envCtx.precipitation[PRECIP_RAIN_CUR];',
        'i < (play->envCtx.precipitation[PRECIP_RAIN_CUR] >> (gNx[NX_LIGHT] && play->csCtx.state==CS_STATE_IDLE));')
    s=s[:a]+block+s[b:]
    anchor='        if ((envCtx->lightSettings.zFar + envCtx->adjZFar) <= ENV_ZFAR_MAX) {'
    return change(s,anchor,'''        if (gNx[NX_FOG] && play->csCtx.state==CS_STATE_IDLE && play->skyboxId==SKYBOX_NORMAL_SKY &&
            lightCtx->fogNear>800 && lightCtx->fogNear<980 && envCtx->adjFogNear==0) {
            lightCtx->fogNear += gNx[NX_FOG]==1 ? 10 : -16;
        }
'''+anchor)

def messages(s):
    a=s.index('void Message_Update(PlayState* play) {')
    before=s[:a]
    after=s[a:]
    for key in ('TEXT_AWAIT_INPUT','TEXT_AWAIT_NEXT','TEXT_DONE'):
        anchor='            case MSGMODE_'+key+':'
        after=change(after,anchor,anchor+'\n                Nx_Archive(play);')
    after=change(after,'(FA_ENABLED(FA_FAST_TEXT) || CHECK_BTN_ALL(input->cur.button, BTN_R) ||',
                       '(FA_ENABLED(FA_FAST_TEXT) || Nx_Seen(play) || CHECK_BTN_ALL(input->cur.button, BTN_R) ||')
    before=change(before,'#include "ootfa_v9_runtime.inc"','#include "ootfa_v9_runtime.inc"\n#include "nx_history.inc"')
    return before+after

def reading(s):
    s=change(s,'static s32 Fa_Reading(PlayState* play)', 'static s32 Fa_SafePage(PlayState* play)')
    return change(s,'return gFaRead && gSaveContext.gameMode','return gSaveContext.gameMode')+'''
static s32 Fa_Reading(PlayState* play) { return gFaRead && Fa_SafePage(play); }
'''

def glyphs(s):
    return change(s,'    Message_DrawTextChar(play, texture, gfxP);','''    if (gNx[NX_GOLD] && entry->kind==OOTFA_V6_GLYPH && msgCtx->textBoxType<=TEXTBOX_TYPE_BLUE) {
        s16 r=msgCtx->textColorR, g=msgCtx->textColorG, b=msgCtx->textColorB;
        s32 choice = sOotfaV6ChoiceCount && msgCtx->choiceIndex<sOotfaV6ChoiceCount &&
            ABS((s32)entry->y+sOotfaV7GlyphRowShift[entry->glyph]-sOotfaV6ChoiceY[msgCtx->choiceIndex])<6;
        if (choice || ((r>g+60 || g>r+60 || b>r+60) && !sOotfaV6ChoiceCount)) {
            msgCtx->textColorR=255;
            msgCtx->textColorG=choice ? 224 : 195;
            msgCtx->textColorB=choice ? 98 : 116;
        }
        Message_DrawTextChar(play,texture,gfxP);
        msgCtx->textColorR=r; msgCtx->textColorG=g; msgCtx->textColorB=b;
    } else Message_DrawTextChar(play, texture, gfxP);''')

def actor(s):
    return change(s,'        gOotfaSecretTick = play->gameplayFrames + 1;', '''        static const u8 areaPoint[]={6,8,8,11,10,9,3,11,11,2,9,0,1,0,5,5,7,7,7,4};
        if (gNx[NX_SECRET] && CHECK_QUEST_ITEM(QUEST_STONE_OF_AGONY) &&
            (u32)gSaveContext.worldMapArea<sizeof(areaPoint)) {
            gNxSecrets |= 1<<areaPoint[gSaveContext.worldMapArea];
        }
        gOotfaSecretTick = play->gameplayFrames + 1;''')

def world(s):
    s=water(s)
    anchor='            if (pauseCtx->worldMapPoints[i] == WORLD_MAP_POINT_STATE_SHOW) {'
    return '#include "nx_progress.h"\n'+change(s,anchor,'''            if (gNx[NX_DEST] && i==Nx_Goal(gSaveContext.save.info.inventory.questItems,!LINK_IS_ADULT)) {
                gDPSetPrimColor(POLY_OPA_DISP++,0,0,255,224,69,pauseCtx->alpha);
                gDPSetEnvColor(POLY_OPA_DISP++,121,43,4,0);
            } else if (gNx[NX_SECRET] && (gNxSecrets & (1<<i))) {
                gDPSetPrimColor(POLY_OPA_DISP++,0,0,103,255,207,pauseCtx->alpha);
                gDPSetEnvColor(POLY_OPA_DISP++,0,66,85,0);
            } else if (pauseCtx->worldMapPoints[i] == WORLD_MAP_POINT_STATE_SHOW) {''')

def choose(s):
    s=change(s,'#include "ootfa_hub_options.inc"','#include "nx_labels.inc"\n#include "ootfa_hub_options.inc"')
    anchor='#include "ootfa_hub_draw.inc"'
    s=change(s,anchor,anchor+'\n#include "nx_report.inc"')
    s=change(s,'Gfx* Atelier_Draw(Gfx* g);','static s32 Nx_Peek(FileSelectState* fs);')
    s=change(s,'\n        FileSelect_DrawWindowContents(&this->state);',
             '\n        if (!gAtOpen && !Nx_Peek(this)) FileSelect_DrawWindowContents(&this->state);')
    s=change(s,'    // do not draw controls text in the options menu\n    if ((',
             '    if (!gAtOpen && !Nx_Peek(this) && ((')
    s=change(s,'(this->configMode >= CM_UNUSED_DELAY)) {\n        const void* hint',
             '(this->configMode >= CM_UNUSED_DELAY))) {\n        const void* hint')
    s=change(s,'''    if (gAtOpen) {
        POLY_OPA_DISP = Atelier_Draw(POLY_OPA_DISP);
    }''','''    POLY_OPA_DISP = Nx_Report(this,POLY_OPA_DISP);''')
    return change(s,'    gOotfaBoxOpen = false;', '    gOotfaBoxOpen = false;\n    gNxSecrets=0;\n    Nx_LogReset();')

def play(s):
    return change(s,'#include "ootfa_wheel.inc"', '''u8 gNx[NX_COUNT];
u16 gNxSecrets;
#include "ootfa_wheel.inc"''')

def pause(s):
    s=change(s,'#include "ootfa_cheat_labels.inc"','#include "ootfa_cheat_labels.inc"\n#include "nx_tabs.inc"')
    s=change(s,'    if (!gOotfaBoxOpen) {','''    if (gOotfaBoxOpen && gNx[NX_LOG] && (gNxJournal || (press & BTN_CUP))) {
        Nx_LogInput(press);
        return true;
    }
    if (!gOotfaBoxOpen) {
        gNxJournal=0;''')
    anchor='    gfx = Ootfa_Label(gfx, &sFaCheatTitle[1], 46, 28, 0xB9F5FF);'
    s=change(s,anchor,'''    gfx = Ootfa_Label(gfx, &sFaNxIcon[sFaQuickTab], 278-t->ink-22, 28, gold);
    gfx = Ootfa_Label(gfx, &sFaNxLog[gNx[NX_LOG]?1:0], 38, 28, 0xB9F5FF);''')
    anchor='    gfx = Ootfa_Box(gfx, 36, 39, 248, 1, 0x476A85);'
    return change(s,anchor,anchor+'''
    if (gNxJournal) {
        gfx=Ootfa_Box(gfx,38,191,244,1,0x476A85);
        gDPPipeSync(gfx++);
        gDPSetTextureFilter(gfx++,G_TF_POINT);
        gDPSetCombineLERP(gfx++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
        t=&sFaNxLog[2+Nx_LogMark()];
        gfx=Ootfa_Label(gfx,t,160-t->ink/2,28,gold);
        t=&sFaNxLog[5];
        gfx=Ootfa_Label(gfx,t,160-t->ink/2,207,0xC6E8FF);
        return Nx_LogDraw(gfx);
    }''')
