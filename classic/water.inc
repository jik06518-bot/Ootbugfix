#include "src/overlays/actors/ovl_Bg_Mizu_Water/z_bg_mizu_water.h"
#include "classic_water.inc"

// A read-only overlay. No map input is remapped, and no room is marked visited.
static Gfx* Classic_Water(PlayState* play, Gfx* g) {
    PauseContext* p=&play->pauseCtx;
    s32 level, hint, i, longshot;
    if (play->sceneId!=SCENE_WATER_TEMPLE || !gNx[NX_WATER] ||
        p->state!=PAUSE_STATE_MAIN || p->mainState!=PAUSE_MAIN_STATE_IDLE ||
        p->pageIndex!=PAUSE_MAP || p->debugState!=PAUSE_DEBUG_STATE_CLOSED) return g;

    if (!(play->state.input[0].cur.button & BTN_CUP)) {
        g=Nx_Begin(g);
        gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
        g=Ootfa_Box(g,96,12,128,17,0x0B2130);
        g=Nx_Ink(g);
        return Nx_Text(g,&sFaWater[0],160,20,120,0xDBF5FF);
    }
    level=Flags_GetSwitch(play,WATER_TEMPLE_WATER_F1_FLAG)?1:
          Flags_GetSwitch(play,WATER_TEMPLE_WATER_F2_FLAG)?2:
          Flags_GetSwitch(play,WATER_TEMPLE_WATER_F3_FLAG)?3:0;
    // Offer a landmark, not an assertion that a particular key is uncollected.
    longshot=gSaveContext.save.info.inventory.items[SLOT_HOOKSHOT]==ITEM_LONGSHOT;
    if (CHECK_DUNGEON_ITEM(DUNGEON_BOSS_KEY,SCENE_WATER_TEMPLE)) hint=10;
    else if (level==1) hint=6;
    else if (level==2) hint=longshot?14:7;
    else if (longshot) hint=9;
    else hint=8;
    g=Classic_Frame(g);
    g=Nx_Text(g,&sFaWater[1],160,39,204,0xFFE198);
    g=Nx_Text(g,&sFaWater[2],160,63,222,0xDCEBFF);
    for (i=1;i<=3;i++) {
        const FaLabel* line=&sFaWater[i+2];
        g=Ootfa_Label(g,line,260-line->ink,68+21*i,i==level?0x72FFD5:0xFFF3DD);
    }
    gDPPipeSync(g++);
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    g=Ootfa_Box(g,59,146,202,1,0x567D9D);
    g=Nx_Ink(g);
    g=Nx_Text(g,&sFaWater[hint],160,163,221,0xFFE198);
    g=Nx_Text(g,&sFaWater[level==2?11:13],160,187,209,0xAAE7F7);
    return Nx_Text(g,&sFaWater[12],160,217,207,0xDAFBFF);
}
