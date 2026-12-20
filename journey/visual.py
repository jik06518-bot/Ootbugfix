"""Model detail selection, wheel ordering and map-only level hints."""
from pathlib import Path
from atelier.prepare import change

ROOT=Path(__file__).parent

def wheel(s):
    anchor='static u8 Wheel_Slot(s32 i) {'
    s=change(s,anchor,(ROOT/'layout.inc').read_text()+'\n'+anchor)
    s=change(s,'    if (!sWheelPage) return tools', '''    i=Nx_Slot(sWheelPage,i);
    if (!sWheelPage) return tools''')
    s=change(s,'            sAtL = sWheelClear = sWheelPage = sAtReady = 0;',
               '            sNxAnchor = sAtL = sWheelClear = sWheelPage = sAtReady = 0;')
    s=change(s,'            sWheelPage = (sWheelPage +','            sNxAnchor=0;\n            sWheelPage = (sWheelPage +')
    s=change(s,'    } else if ((pressed & BTN_Z) && Fa_CanUndo()) {','''    } else if ((pressed & BTN_DUP) && gNx[NX_ROTATE]) {
        Nx_Layout(sWheelPage,sWheelPick);
        if (!sNxAnchor) Wheel_Load(play);
    } else if ((pressed & BTN_Z) && Fa_CanUndo()) {''')
    s=change(s,'        if (i == sWheelPick) {','''        if (sNxAnchor==i+1) {
            gDPSetPrimColor(g++, 0, 0, 46, 255, 202, 255);
        } else if (i == sWheelPick) {''')
    return change(s,'        s32 size = sWheelPick == i ? 32 : 26;', '''        s32 size = (sWheelPick == i ? 32 : 26) + (gNx[NX_SCALE]==1 ? -4 : gNx[NX_SCALE]==2 ? 2 : 0);''')

def player(s):
    s=change(s,'!Player_ItemIsItemAction(Atelier_PadItem(play,2), maskItemAction)) {','''!Player_ItemIsItemAction(Atelier_PadItem(play,2), maskItemAction) &&
            !(gNx[NX_GEAR] && !LINK_IS_ADULT && !play->interfaceCtx.restrictions.tradeItems &&
              Player_ItemIsItemAction(gSaveContext.save.info.inventory.items[SLOT_TRADE_CHILD], maskItemAction))) {''')
    s=change(s,'''        Mtx* bunnyEarMtx = GRAPH_ALLOC(play->state.gfxCtx, 2 * sizeof(Mtx));

        if (this->currentMask == PLAYER_MASK_BUNNY) {''','''        if (this->currentMask == PLAYER_MASK_BUNNY) {
            Mtx* bunnyEarMtx = GRAPH_ALLOC(play->state.gfxCtx, 2 * sizeof(Mtx));''')
    # Masks attach to the native head matrix. Keep its near mesh at typical dialogue distances.
    anchor='        if ((this->csAction != PLAYER_CSACTION_NONE) || (Player_CheckHostileLockOn(this) && 0) ||'
    s=change(s,anchor,'''        static u8 sNxNear;
        f32 cutoff=160.0f;
        s32 variant = gAtPrevious && this==GET_PLAYER(play);
        if (variant) {
            if (play->gameplayFrames<3) sNxNear=0;
            if (!LINK_IS_ADULT && this->currentMask!=PLAYER_MASK_NONE) cutoff+=38.0f;
            cutoff+=sNxNear ? 10.0f : -10.0f;
        }
'''+anchor)
    return change(s,'''            (this->actor.projectedPos.z < 160.0f)) {
            lod = 0;
        } else {
            lod = 1;
        }''','''            (this->actor.projectedPos.z < cutoff)) {
            lod = 0;
        } else {
            lod = 1;
        }
        if (variant) sNxNear=!lod;''')

def water(s):
    # IDs 8, 7 and 6 are F1, F2 and F3 respectively. Highlight only floors already drawn.
    anchor='    gSPVertex(POLY_OPA_DISP++, &pauseCtx->mapPageVtx[84], 32, 0);'
    s=change(s,anchor,anchor+'''
    if (gNx[NX_WATER] && play->sceneId==SCENE_WATER_TEMPLE) {
        if (Flags_GetSwitch(play,WATER_TEMPLE_WATER_F1_FLAG)) water=8;
        else if (Flags_GetSwitch(play,WATER_TEMPLE_WATER_F2_FLAG)) water=7;
        else if (Flags_GetSwitch(play,WATER_TEMPLE_WATER_F3_FLAG)) water=6;
    }''')
    s=change(s,'    static void* floorIconTexs[] = {','    s32 water=0;\n    static void* floorIconTexs[] = {')
    anchor='            if (i != (pauseCtx->dungeonMapSlot - 3)) {'
    s=change(s,anchor,anchor+'''
                if (water) {
                    gDPPipeSync(POLY_OPA_DISP++);
                    if (gMapData->floorID[interfaceCtx->unk_25A][i]==water) {
                        gDPSetPrimColor(POLY_OPA_DISP++,0,0,66,255,194,pauseCtx->alpha);
                    } else {
                        gDPSetPrimColor(POLY_OPA_DISP++,0,0,255,255,200,pauseCtx->alpha);
                    }
                }''')
    anchor='    gDPSetPrimColor(POLY_OPA_DISP++, 0, 0, 150, 150, 255, pauseCtx->alpha);'
    return '#include "src/overlays/actors/ovl_Bg_Mizu_Water/z_bg_mizu_water.h"\n'+change(s,anchor,'''    if (water && gMapData->floorID[interfaceCtx->unk_25A][pauseCtx->dungeonMapSlot-3]==water) {
        gDPSetPrimColor(POLY_OPA_DISP++,0,0,66,255,194,pauseCtx->alpha);
    } else if (water) {
        gDPSetPrimColor(POLY_OPA_DISP++,0,0,255,192,70,pauseCtx->alpha);
    } else {
    '''+anchor+'''
    }''')
