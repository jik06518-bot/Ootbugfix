// Included by z_play.c. No changes to the pause overlay, SRAM, or inventory layout.
#include "gfx_setupdl.h"
#include "ootfa_panel.h"
#include "ootfa_wheel_art.inc"

#define WHEEL_OPEN 4
#define WHEEL_EDGE 20

static u8 sWheelHold, sWheelPage, sWheelButton;
static s8 sWheelPick;
static u8 sWheelItems[8];
static u8 sWheelBlocked[8];
static u16 sWheelIcons[8][WHEEL_EDGE * WHEEL_EDGE] ALIGNED(16);

// Fixed positions, clockwise from north. A missing tool leaves an empty sector.
static u8 Wheel_Slot(s32 i) {
    static const u8 tools[2][8] = {
        { SLOT_BOW, SLOT_HOOKSHOT, SLOT_BOMB, SLOT_BOMBCHU, SLOT_OCARINA, SLOT_HAMMER,
          SLOT_DEKU_NUT, SLOT_LENS_OF_TRUTH },
        { SLOT_SLINGSHOT, SLOT_BOOMERANG, SLOT_BOMB, SLOT_BOMBCHU, SLOT_OCARINA, SLOT_DEKU_STICK,
          SLOT_DEKU_NUT, SLOT_LENS_OF_TRUTH }
    };
    static const u8 pouch[8] = { SLOT_DINS_FIRE, SLOT_FARORES_WIND, SLOT_NAYRUS_LOVE, SLOT_BOTTLE_1,
                                SLOT_BOTTLE_2, SLOT_BOTTLE_3, SLOT_BOTTLE_4, SLOT_TRADE_ADULT };
    if (!sWheelPage) return tools[!LINK_IS_ADULT][i];
    return i == 7 && !LINK_IS_ADULT ? SLOT_TRADE_CHILD : pouch[i];
}

static u8 Wheel_Item(PlayState* play, s32 slot) {
    InterfaceContext* ui = &play->interfaceCtx;
    u8 id = gSaveContext.save.info.inventory.items[slot];
    if (id > ITEM_CLAIM_CHECK || id == ITEM_SOLD_OUT) return ITEM_NONE;
    if (slot >= SLOT_BOTTLE_1 && slot <= SLOT_BOTTLE_4) {
        return ui->restrictions.bottles || id < ITEM_BOTTLE_EMPTY || id > ITEM_BOTTLE_POE ? ITEM_NONE : id;
    }
    if (SLOT(id) != slot) return ITEM_NONE;
    if (slot >= SLOT_TRADE_ADULT) return ui->restrictions.tradeItems ? ITEM_NONE : id;
    if (slot == SLOT_OCARINA) return ui->restrictions.ocarina ? ITEM_NONE : id;
    if (ui->restrictions.all || (slot == SLOT_HOOKSHOT && ui->restrictions.hookshot) ||
        (slot == SLOT_FARORES_WIND && ui->restrictions.farores) ||
        ((slot == SLOT_DINS_FIRE || slot == SLOT_NAYRUS_LOVE) && ui->restrictions.dinsNayrus)) return ITEM_NONE;
    return id;
}

// Compare to tan(22.5 degrees) in integer arithmetic. A neutral stick cancels.
static s32 Wheel_Sector(s32 x, s32 y) {
    s32 ax = x < 0 ? -x : x;
    s32 ay = y < 0 ? -y : y;
    if (x*x + y*y < 24*24) return -1;
    if (ax * 256 < ay * 106) return y > 0 ? 0 : 4;
    if (ay * 256 < ax * 106) return x > 0 ? 2 : 6;
    if (x > 0) return y > 0 ? 1 : 3;
    return y > 0 ? 7 : 5;
}

// Retain the previous target on the other C button when moving a tool.
// Compare slots rather than item IDs: identical bottles are independent.
static void Wheel_Equip(PlayState* play) {
    ItemEquips* e = &gSaveContext.save.info.equips;
    s32 slot, id, i;
    if (sWheelPick < 0) return;
    slot = Wheel_Slot(sWheelPick);
    id = Wheel_Item(play, slot);
    if (id == ITEM_NONE || id != sWheelItems[sWheelPick]) return;
    for (i = 1; i <= 3; i++) {
        if (i != sWheelButton && e->cButtonSlots[i-1] == slot) {
            e->buttonItems[i] = e->buttonItems[sWheelButton];
            e->cButtonSlots[i-1] = e->buttonItems[i] == ITEM_NONE ? SLOT_NONE : e->cButtonSlots[sWheelButton-1];
            if (e->buttonItems[i] != ITEM_NONE) Interface_LoadItemIcon1(play, i);
            break;
        }
    }
    e->buttonItems[sWheelButton] = id;
    e->cButtonSlots[sWheelButton-1] = slot;
    Interface_LoadItemIcon1(play, sWheelButton);
    SFX_PLAY_CENTERED(NA_SE_SY_DECIDE);
}

// One DMA per occupied slot on opening and page changes only. The temporary
// RGBA32 buffer lives for this frame; each cached RGBA16 thumbnail costs 800 B.
static void Wheel_Load(PlayState* play) {
    u8* src = GRAPH_ALLOC(play->state.gfxCtx, ITEM_ICON_SIZE);
    s32 i, x, y;
    for (i = 0; i < 8; i++) {
        s32 slot = Wheel_Slot(i);
        u8 id = gSaveContext.save.info.inventory.items[slot];
        if (id > ITEM_CLAIM_CHECK || id == ITEM_SOLD_OUT) id = ITEM_NONE;
        sWheelBlocked[i] = id != ITEM_NONE && Wheel_Item(play, slot) == ITEM_NONE;
        sWheelItems[i] = id;
        if (id == ITEM_NONE) continue;
        DMA_REQUEST_SYNC(src, GET_ITEM_ICON_VROM(id), ITEM_ICON_SIZE, __FILE__, __LINE__);
        for (y = 0; y < WHEEL_EDGE; y++) {
            for (x = 0; x < WHEEL_EDGE; x++) {
                s32 tx = (x * 32 + 16) / WHEEL_EDGE;
                s32 ty = (y * 32 + 16) / WHEEL_EDGE;
                u8* p = src + (ty * 32 + tx) * 4;
                sWheelIcons[i][y * WHEEL_EDGE + x] =
                    GPACK_RGBA5551(p[0] >> sWheelBlocked[i], p[1] >> sWheelBlocked[i],
                                    p[2] >> sWheelBlocked[i], p[3] >= 100);
            }
        }
    }
}

static s32 Wheel_Allowed(PlayState* play) {
    Player* p = GET_PLAYER(play);
    return FA_ENABLED(FA_SHORTCUTS) && gSaveContext.gameMode == GAMEMODE_NORMAL &&
           play->state.running && !IS_PAUSED(&play->pauseCtx) && !play->haltAllActors &&
           play->gameOverCtx.state == GAMEOVER_INACTIVE && play->msgCtx.msgMode == MSGMODE_NONE &&
           !play->transitionTrigger && !play->transitionMode && play->csCtx.state == CS_STATE_IDLE &&
           !play->shootingGalleryStatus && !play->bombchuBowlingStatus && gSaveContext.minigameState != 1 &&
           gSaveContext.save.info.playerData.health > 0 && p && p->actor.update && !p->rideActor &&
           (p->actor.bgCheckFlags & BGCHECKFLAG_GROUND) && !p->textboxBtnCooldownTimer &&
           !(p->stateFlags1 & (PLAYER_STATE1_CARRYING_ACTOR | PLAYER_STATE1_TALKING | PLAYER_STATE1_DEAD |
                               PLAYER_STATE1_23 | PLAYER_STATE1_27 | PLAYER_STATE1_SHIELDING |
                               PLAYER_STATE1_CHARGING_SPIN_ATTACK)) &&
           !(p->stateFlags2 & (PLAYER_STATE2_USING_OCARINA | PLAYER_STATE2_CRAWLING)) && !Play_InCsMode(play);
}

// Tap L retains minimap behavior. Only an unmodified hold opens the dial.
// While open the world update is suspended. Never synthesize a use-item press.
static s32 Wheel_Input(PlayState* play) {
    Input* in = &play->state.input[0];
    u16 pressed = in->press.button;
    if (!sWheelHold && (!(pressed & BTN_L) || in->cur.button != BTN_L)) return false;
    if (!Wheel_Allowed(play)) {
        sWheelHold = 0;
        return false;
    }
    if (sWheelHold < WHEEL_OPEN) {
        if (!(in->cur.button & BTN_L)) {
            if (in->cur.button == 0) in->press.button |= BTN_L;
            sWheelHold = 0;
            return false;
        }
        if (in->cur.button != BTN_L) {
            sWheelHold = 0;
            return false;
        }
        in->press.button &= ~BTN_L;
        if (++sWheelHold < WHEEL_OPEN) return false;
        sWheelPage = 0;
        sWheelButton = 2;
        Wheel_Load(play);
    }
    sWheelPick = Wheel_Sector(in->cur.stick_x, in->cur.stick_y);
    if (pressed & (BTN_B | BTN_START)) {
        sWheelHold = 0;
    } else if (!(in->cur.button & BTN_L)) {
        Wheel_Equip(play);
        sWheelHold = 0;
    } else {
        if (pressed & BTN_R) {
            sWheelPage ^= 1;
            Wheel_Load(play);
        }
        if (pressed & BTN_CLEFT) sWheelButton = 1;
        if (pressed & BTN_CDOWN) sWheelButton = 2;
        if (pressed & BTN_CRIGHT) sWheelButton = 3;
    }
    in->press.button = 0;
    return true;
}

static Gfx* Wheel_Text(Gfx* gfx, s32 label, s32 x, s32 y, u32 rgb) {
    const FaLabel* t = &sWheelText[label];
    return Ootfa_Label(gfx, t, x - t->width/2, y, rgb);
}

static void Wheel_Draw(PlayState* play) {
    static const s8 dx[8] = { 0,40,56,40,0,-40,-56,-40 };
    static const s8 dy[8] = { -56,-40,0,40,56,40,0,-40 };
    s32 i, x, y;
    Gfx* g;
    OPEN_DISPS(play->state.gfxCtx, __FILE__, __LINE__);
    Gfx_SetupDL_39Overlay(play->state.gfxCtx);
    g = OVERLAY_DISP;
    gDPPipeSync(g++);
    gDPSetCycleType(g++, G_CYC_1CYCLE);
    gDPSetRenderMode(g++, G_RM_CLD_SURF, G_RM_CLD_SURF2);
    gDPSetCombineMode(g++, G_CC_PRIMITIVE, G_CC_PRIMITIVE);
    gDPSetPrimColor(g++, 0, 0, 5, 12, 19, 144);
    gDPFillRectangle(g++, 0, 0, 320, 240);
    g = Ootfa_Box(g, 50, 201, 220, 24, 0x102331);
    g = Ootfa_Box(g, 50, 201, 220, 1, 0xCCAE72);
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++, G_TF_POINT);
    gDPSetPrimColor(g++, 0, 0, 218, 164, 77, 255);
    gDPSetEnvColor(g++, 12, 30, 43, 255);
    gDPSetCombineLERP(g++, TEXEL0, 0, PRIMITIVE, ENVIRONMENT, 0,0,0,TEXEL0,
                      TEXEL0, 0, PRIMITIVE, ENVIRONMENT, 0,0,0,TEXEL0);
    gDPLoadTextureBlock_4b(g++, sWheelFace, G_IM_FMT_IA, 80, 80, 0,
                           G_TX_CLAMP, G_TX_CLAMP, 0, 0, 0, 0);
    for (i = 0; i < 4; i++) {
        x = i & 1 ? 80 : 160;
        y = i & 2 ? 32 : 112;
        gSPTextureRectangle(g++, x*4, y*4, (x+80)*4, (y+80)*4, G_TX_RENDERTILE,
            (i&1) ? 79*32 : 0, (i&2) ? 79*32 : 0, (i&1) ? -1024 : 1024, (i&2) ? -1024 : 1024);
    }
    gDPPipeSync(g++);
    gDPSetCombineLERP(g++, 0,0,0,PRIMITIVE, TEXEL0,0,PRIMITIVE,0,
                          0,0,0,PRIMITIVE, TEXEL0,0,PRIMITIVE,0);
    gDPLoadTextureBlock_4b(g++, sWheelMark, G_IM_FMT_I, 32, 32, 0, G_TX_CLAMP, G_TX_CLAMP, 0,0,0,0);
    for (i = 0; i < 8; i++) {
        s32 empty = sWheelItems[i] == ITEM_NONE;
        s32 size = sWheelPick == i ? 40 : empty ? 6 : 34;
        x = 160 + dx[i] - size/2;
        y = 112 + dy[i] - size/2;
        if (i == sWheelPick) {
            gDPSetPrimColor(g++, 0, 0, 255, (empty || sWheelBlocked[i]) ? 121 : 211, 92, 255);
        } else {
            gDPSetPrimColor(g++, 0, 0, empty ? 139 : 13, empty ? 148 : 35, empty ? 146 : 50, 255);
        }
        gSPTextureRectangle(g++, x*4, y*4, (x+size)*4, (y+size)*4, G_TX_RENDERTILE,
                            0, 0, 32768/size, 32768/size);
    }
    g = Wheel_Text(g, sWheelPage, 160, 101, 0xFFDC82);
    g = Wheel_Text(g, sWheelPick >= 0 && sWheelBlocked[sWheelPick] ? 7 :
                   sWheelPick >= 0 && sWheelItems[sWheelPick] == ITEM_NONE ? 8 : 1 + sWheelButton,
                   160, 121, 0xFFFFFF);
    g = Wheel_Text(g, 10, 252, 214, 0xFFDC82);
    g = Wheel_Text(g, 5, 225, 214, 0xFFFFFF);
    g = Wheel_Text(g, 12, 193, 214, 0xFFDC82);
    g = Wheel_Text(g, 9, 157, 214, 0xFFFFFF);
    g = Wheel_Text(g, 11, 110, 214, 0xFFDC82);
    g = Wheel_Text(g, 6, 80, 214, 0xFFFFFF);
    gDPPipeSync(g++);
    gDPSetCombineMode(g++, G_CC_DECALRGBA, G_CC_DECALRGBA);
    gDPSetTextureFilter(g++, G_TF_BILERP);
    for (i = 0; i < 8; i++) {
        s32 size = sWheelPick == i ? 32 : 26;
        if (sWheelItems[i] == ITEM_NONE) continue;
        x = 160 + dx[i] - size/2;
        y = 112 + dy[i] - size/2;
        gDPLoadTextureBlock(g++, sWheelIcons[i], G_IM_FMT_RGBA, G_IM_SIZ_16b, WHEEL_EDGE, WHEEL_EDGE,
                            0, G_TX_CLAMP, G_TX_CLAMP, 0,0,0,0);
        gSPTextureRectangle(g++, x*4, y*4, (x+size)*4, (y+size)*4, G_TX_RENDERTILE,
                            0, 0, WHEEL_EDGE*1024/size, WHEEL_EDGE*1024/size);
    }
    gDPPipeSync(g++);
    OVERLAY_DISP = g;
    CLOSE_DISPS(play->state.gfxCtx, __FILE__, __LINE__);
}
