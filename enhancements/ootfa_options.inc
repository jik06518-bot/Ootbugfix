/* Draw an RTL panel in the original options state, including analog input.
 * The overlay holds the labels only while selecting a file. */
typedef struct {
    const u64* pixels;
    u8 width, height, ink;
} FaLabel;

#include "ootfa_labels.inc"

static u8 sFaPage;
static u8 sFaRow;
static const u16 sFaFlags[] = {
    0, 0, FA_FAST_TEXT, FA_ALARM_MASK, FA_CONTRAST,
    FA_SHORTCUTS, FA_REPEAT, FA_PICKUP, FA_SHOP, FA_INVERT,
    FA_CLIMB, FA_PUSH, FA_SWIM, FA_HOOD, FA_HARD,
};

static s32 Ootfa_Value(s32 row) {
    switch (row) {
        case 0: return gSaveContext.soundSetting;
        case 1: return 4 + gSaveContext.zTargetSetting;
        case 2: return 6 + FA_ENABLED(FA_FAST_TEXT);
        case 3: return 8 + ((gOotfaOptions & FA_ALARM_MASK) >> 1);
    }
    if (row >= 15) return 13 + row - 15;
    return 11 + FA_ENABLED(sFaFlags[row]);
}

void Ootfa_OptionsInput(FileSelectState* fs) {
    u16 press = fs->state.input[0].press.button;
    s32 row = sFaPage * 5 + sFaRow;
    s32 step = fs->stickAdjX < -30 ? -1 : 1;
    if (press & (BTN_L | BTN_R)) {
        sFaPage = (sFaPage + ((press & BTN_R) ? 1 : 3)) % 4;
        sFaRow = 0;
    } else if (sFaPage == 3) {
        return;
    } else if (fs->stickAdjY > 30 || fs->stickAdjY < -30) {
        sFaRow = (sFaRow + (fs->stickAdjY > 30 ? 4 : 1)) % 5;
    } else if ((press & BTN_A) || fs->stickAdjX < -30 || fs->stickAdjX > 30) {
        if (row == 0) {
            gSaveContext.soundSetting = (gSaveContext.soundSetting + step + 4) % 4;
        } else if (row == 1) {
            gSaveContext.zTargetSetting ^= 1;
        } else if (row == 3) {
            s32 next = (Ootfa_Value(row) - 8 + step + 3) % 3;
            gOotfaOptions = (gOotfaOptions & ~FA_ALARM_MASK) | (next << 1);
        } else {
            gOotfaOptions ^= sFaFlags[row];
        }
    } else {
        return;
    }
    SFX_PLAY_CENTERED(NA_SE_SY_FSEL_CURSOR);
}

static Gfx* Ootfa_Box(Gfx* gfx, s32 x, s32 y, s32 w, s32 h, u32 rgb) {
    gDPSetPrimColor(gfx++, 0, 0, rgb >> 16, (rgb >> 8) & 255, rgb & 255, 255);
    gDPFillRectangle(gfx++, x, y, x + w, y + h);
    return gfx;
}

static Gfx* Ootfa_Label(Gfx* gfx, const FaLabel* t, s32 x, s32 centerY, u32 rgb) {
    s32 y = centerY - t->height / 2;
    gDPSetPrimColor(gfx++, 0, 0, rgb >> 16, (rgb >> 8) & 255, rgb & 255, 255);
    gDPLoadTextureBlock_4b(gfx++, t->pixels, G_IM_FMT_I, t->width, t->height, 0,
                           G_TX_CLAMP, G_TX_CLAMP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
    gSPTextureRectangle(gfx++, x << 2, y << 2, (x + t->width) << 2, (y + t->height) << 2,
                        G_TX_RENDERTILE, 0, 0, 1 << 10, 1 << 10);
    return gfx;
}

static Gfx* Ootfa_DrawOptions(Gfx* gfx) {
    s32 i;
    s32 active = sFaPage != 3;
    u32 accent = FA_ENABLED(FA_CONTRAST) ? 0xFFDA65 : 0x82DEEF;
    u32 paper = FA_ENABLED(FA_CONTRAST) ? 0x060F20 : 0x122948;
    const FaLabel* label;

    gSPDisplayList(gfx++, sScreenFillSetupDL);
    gfx = Ootfa_Box(gfx, 29, 22, 262, 196, 0x527893);
    gfx = Ootfa_Box(gfx, 30, 23, 260, 194, paper);
    gfx = Ootfa_Box(gfx, 35, 51, 250, 1, 0x44647F);
    gfx = Ootfa_Box(gfx, 35 + (3 - sFaPage) * 63, 49, 61, 3, accent);
    for (i = 0; i < 5; i++) {
        if (active && i == sFaRow) {
            gfx = Ootfa_Box(gfx, 36, 57 + 26 * i, 248, 24, 0x215278);
            gfx = Ootfa_Box(gfx, 280, 57 + 26 * i, 4, 24, accent);
        } else if (i & 1) {
            gfx = Ootfa_Box(gfx, 36, 57 + 26 * i, 248, 24, 0x15304D);
        }
    }
    gfx = Ootfa_Box(gfx, 35, 188, 250, 1, 0x44647F);
    gDPPipeSync(gfx++);
    gDPSetTextureFilter(gfx++, G_TF_POINT);
    gDPSetCombineLERP(gfx++, 0, 0, 0, PRIMITIVE, TEXEL0, 0, PRIMITIVE, 0,
                      0, 0, 0, PRIMITIVE, TEXEL0, 0, PRIMITIVE, 0);
    for (i = 0; i < 4; i++) {
        label = &sFaTabs[i];
        gfx = Ootfa_Label(gfx, label, 66 + (3-i)*63 - label->ink/2, 37,
                          i == sFaPage ? accent : 0xCAE1EE);
    }
    for (i = 0; i < 5; i++) {
        s32 row = 5 * sFaPage + i;
        label = &sFaRows[row];
        gfx = Ootfa_Label(gfx, label, 272 - label->ink, 69 + i * 26, 0xFFFFFF);
        label = &sFaValues[Ootfa_Value(row)];
        gfx = Ootfa_Label(gfx, label, 86 - label->ink/2, 69 + i * 26,
                         active && i == sFaRow ? accent : 0x98FFDF);
    }
    gfx = Ootfa_Label(gfx, &sFaFooter[0], 208, 202, 0xB9F5FF);
    if (active) gfx = Ootfa_Label(gfx, &sFaFooter[1], 141, 202, 0xB9F5FF);
    gfx = Ootfa_Label(gfx, &sFaFooter[2], 50, 202, 0xB9F5FF);
    return gfx;
}
