/* Overlay-local navigation. Only the active modifiers outlive the pause screen. */
#include "ootfa_panel.h"
#include "ootfa_cheat_labels.inc"

static u8 sFaChoice;
static s8 sFaLastAxis;
static u8 sFaQuickTab;
// Order matches FA_LOOK_X through FA_MAP_DIM. Index into the value masks
// rather than baking an extra copy of common labels into the overlay.
static const u8 sFaTuneCounts[FA_TUNE_COUNT] = { 3, 3, 2, 3, 4, 3 };
static const u8 sFaTuneValues[FA_TUNE_COUNT][4] = {
    { 10, 13, 12 }, { 10, 13, 12 }, { 0, 1 }, { 0, 14, 15 },
    { 10, 16, 17, 18 }, { 10, 16, 17 },
};

static s32 Ootfa_PanelRows(void) {
    return sFaQuickTab == 3 ? FA_TUNE_COUNT : 9;
}

static const u16 sFaQuickFlags[] = {
    FA_WIDE, FA_STEADY, FA_AIM, FA_CENTER, FA_INK, FA_INVERT, FA_FAST_TEXT, FA_ALARM_MASK, FA_CONTRAST,
    FA_SHORTCUTS, FA_REPEAT, FA_PICKUP, FA_SHOP, FA_CLIMB, FA_PUSH, FA_SWIM, FA_HOOD, FA_HARD,
};

static s32 Ootfa_QuickValue(s32 index) {
    if (index < 5) return FA_VIEW(sFaQuickFlags[index]);
    if (index == 6) return FA_ENABLED(FA_FAST_TEXT) ? 12 : 10;
    if (index == 7) return 9 + ((gOotfaOptions & FA_ALARM_MASK) >> 1);
    return FA_ENABLED(sFaQuickFlags[index]);
}

static void Ootfa_QuickChange(s32 index, s32 reverse) {
    u16 flag = sFaQuickFlags[index];
    Ootfa_KeepOptions();
    if (index < 5) {
        gOotfaView ^= flag;
    } else if (flag == FA_ALARM_MASK) {
        s32 next = (Ootfa_QuickValue(index) - 9 + (reverse ? 2 : 1)) % 3;
        gOotfaOptions = (gOotfaOptions & ~FA_ALARM_MASK) | (next << 1);
    } else {
        gOotfaOptions ^= flag;
        if (flag == FA_CONTRAST) Ootfa_UpdateHUDPalette();
    }
}

static s32 Ootfa_CheatInput(PauseContext* pause, Input* input) {
    u16 press = input->press.button;
    s8 axis = input->rel.stick_y > 35 ? 1 : (input->rel.stick_y < -35 ? -1 : 0);

    if (pause->state != PAUSE_STATE_MAIN || pause->debugState != PAUSE_DEBUG_STATE_CLOSED ||
        (pause->mainState != PAUSE_MAIN_STATE_IDLE && pause->mainState != PAUSE_MAIN_STATE_IDLE_CURSOR_ON_SONG)) {
        gOotfaBoxOpen = false;
        return false;
    }
    if (!gOotfaBoxOpen) {
        if (!(press & BTN_L)) return false;
        gOotfaBoxOpen = true;
        sFaChoice = 0;
        sFaQuickTab = 0;
        sFaLastAxis = axis;
    } else if (press & (BTN_B | BTN_L | BTN_START)) {
        gOotfaBoxOpen = false;
    } else if (press & BTN_Z) {
        sFaQuickTab = (sFaQuickTab + 1) % 4;
        sFaChoice = 0;
    } else if (press & BTN_R) {
        if (sFaQuickTab == 0) {
            gOotfaCheats = 0;
            gOotfaOutfit = 0;
        } else {
            Ootfa_RestoreOptions();
            Ootfa_UpdateHUDPalette();
        }
    } else if ((press & BTN_DUP) || (axis > 0 && sFaLastAxis <= 0)) {
        sFaChoice = sFaChoice ? sFaChoice - 1 : Ootfa_PanelRows() - 1;
    } else if ((press & BTN_DDOWN) || (axis < 0 && sFaLastAxis >= 0)) {
        sFaChoice = (sFaChoice + 1) % Ootfa_PanelRows();
    } else if (press & (BTN_A | BTN_DLEFT | BTN_DRIGHT)) {
        if (sFaQuickTab == 3) {
            s32 count = sFaTuneCounts[sFaChoice];
            s32 step = (press & BTN_DLEFT) ? count - 1 : 1;
            gOotfaTune[sFaChoice] = (gOotfaTune[sFaChoice] + step) % count;
        } else if (sFaQuickTab != 0) {
            Ootfa_QuickChange(9 * (sFaQuickTab - 1) + sFaChoice, press & BTN_DLEFT);
        } else if (sFaChoice == 8) {
            gOotfaOutfit = (gOotfaOutfit + ((press & BTN_DLEFT) ? 6 : 1)) % 7;
        } else {
            gOotfaCheats ^= 1 << sFaChoice;
        }
    } else {
        sFaLastAxis = axis;
        return true;
    }
    sFaLastAxis = axis;
    SFX_PLAY_CENTERED(NA_SE_SY_DECIDE);
    return true;
}

static Gfx* Ootfa_DrawCheats(Gfx* gfx) {
    s32 i;
    const FaLabel* t;
    s32 rows = Ootfa_PanelRows();
    u32 gold = FA_ENABLED(FA_CONTRAST) ? 0xFFDA65 : 0xAEF1FF;
    static const u32 swatch[] = { 0xFFFFFF, 0x181C2C, 0xE0E3F7, 0x59279A, 0x10A49B, 0xE8991B, 0xC62466 };

    gfx = Gfx_SetupDL_39(gfx);
    gDPPipeSync(gfx++);
    gDPSetCycleType(gfx++, G_CYC_1CYCLE);
    gDPSetRenderMode(gfx++, G_RM_CLD_SURF, G_RM_CLD_SURF2);
    gDPSetCombineMode(gfx++, G_CC_PRIMITIVE, G_CC_PRIMITIVE);
    gfx = Ootfa_Box(gfx, 29, 15, 262, 210, 0x6199AF);
    gfx = Ootfa_Box(gfx, 30, 16, 260, 208, 0x07152C);
    gfx = Ootfa_Box(gfx, 36, 39, 248, 1, 0x476A85);
    for (i = 0; i < rows; ++i) {
        s32 y = 42 + i * 18;
        if (sFaChoice == i) {
            gfx = Ootfa_Box(gfx, 36, y, 248, 18, 0x245478);
            gfx = Ootfa_Box(gfx, 280, y, 4, 18, gold);
        } else if (i & 1) {
            gfx = Ootfa_Box(gfx, 36, y, 248, 18, 0x15304D);
        }
    }
    if (sFaQuickTab == 0 && gOotfaOutfit != 0) {
        gfx = Ootfa_Box(gfx, 48, 189, 12, 12, 0xF5FAFF);
        gfx = Ootfa_Box(gfx, 49, 190, 10, 10, swatch[gOotfaOutfit]);
    }
    gfx = Ootfa_Box(gfx, 36, 205, 248, 1, 0x476A85);
    gDPPipeSync(gfx++);
    gDPSetTextureFilter(gfx++, G_TF_POINT);
    gDPSetCombineLERP(gfx++, 0, 0, 0, PRIMITIVE, TEXEL0, 0, PRIMITIVE, 0,
                      0, 0, 0, PRIMITIVE, TEXEL0, 0, PRIMITIVE, 0);
    t = &sFaCheatTitle[sFaQuickTab ? sFaQuickTab + 1 : 0];
    gfx = Ootfa_Label(gfx, t, 274 - t->ink, 28, gold);
    gfx = Ootfa_Label(gfx, &sFaCheatTitle[1], 46, 28, 0xB9F5FF);
    for (i = 0; i < rows; ++i) {
        s32 value = i == 8 ? 2 + gOotfaOutfit : FA_CHEAT(1 << i);
        if (sFaQuickTab == 3) {
            value = sFaTuneValues[i][gOotfaTune[i]];
        } else if (sFaQuickTab) {
            value = Ootfa_QuickValue(9 * (sFaQuickTab - 1) + i);
        }
        t = &sFaCheatRows[9 * sFaQuickTab + i];
        gfx = Ootfa_Label(gfx, t, 271 - t->ink, 51 + 18 * i, 0xFFFFFF);
        t = &sFaCheatValues[value];
        gfx = Ootfa_Label(gfx, t, 94 - t->ink / 2, 51 + 18 * i,
                          sFaChoice == i ? gold : (value == 1 ? 0x83FFBF : 0xC8DDEC));
    }
    if (sFaQuickTab == 3) {
        t = &sFaTuneHint[sFaChoice];
        gfx = Ootfa_Label(gfx, t, 160 - t->ink / 2, 178, 0xB9F5FF);
    }
    for (i = 0; i < 4; i++) {
        t = &sFaCheatHelp[i == 2 && sFaQuickTab ? 4 : i];
        gfx = Ootfa_Label(gfx, t, 253 - i * 62 - t->ink / 2, 215, 0xB9F5FF);
    }
    return gfx;
}
