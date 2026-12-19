#include "ootfa_atlas.inc"

u8 gAt[AT_COUNT], gAtPrevious;
u8 gAtOpen, gAtMuted, gAtSprint, gAtJump, gAtPad[3], gAtError;
static u8 sAtPage, sAtRow;

// Return true even on the closing frame to avoid activating a file or erasing a save.
s32 Atelier_Input(Input* input, s32 options) {
    static const u8 cycles[] = {5,7,4,2,2,2,2,2,2,2};
    u16 press = input->press.button;
    s32 index;
    if (!gAtOpen) {
        if (!(press & (options ? BTN_Z : BTN_L))) return false;
        gAtOpen = true;
        sAtPage = sAtRow = 0;
    } else if (press & (BTN_B | BTN_START)) {
        gAtOpen = false;
    } else if (press & (BTN_L | BTN_R)) {
        sAtPage = (sAtPage + ((press & BTN_R) ? 1 : 3)) % 4;
        sAtRow = 0;
    } else if (sAtPage < 2) {
        if (press & (BTN_DDOWN | BTN_DUP)) {
            sAtRow = (sAtRow + ((press & BTN_DUP) ? 4 : 1)) % 5;
        } else if (press & (BTN_A | BTN_DLEFT | BTN_DRIGHT)) {
            index = sAtPage * 5 + sAtRow;
            gAt[index] = (gAt[index] + ((press & BTN_DLEFT) ? cycles[index] - 1 : 1)) % cycles[index];
            if (index == AT_PAD && gAt[AT_PAD]) gAt[AT_WHEEL] = 1;
        }
    }
    input->press.button = 0;
    return true;
}

static Gfx* Atelier_Center(Gfx* g, const FaLabel* t, s32 x, s32 y, u32 color) {
    return Ootfa_Label(g, t, x-t->ink/2, y, color);
}

Gfx* Atelier_Draw(Gfx* g, s32 options) {
    static const u8 offsets[] = {2,7,14,0,0,0,0,0,0,0};
    static const u32 paint[] = {0x236A25,0x181C2C,0xE0E3F7,0x59279A,0x10A49B,0xE8991B,0xC62466};
    const FaLabel* t;
    s32 i, y, k;
    g = Gfx_SetupDL_39(g);
    gDPPipeSync(g++);
    gDPSetCycleType(g++, G_CYC_1CYCLE);
    gDPSetRenderMode(g++, G_RM_CLD_SURF, G_RM_CLD_SURF2);
    gDPSetCombineMode(g++, G_CC_PRIMITIVE, G_CC_PRIMITIVE);
    if (gAtOpen) {
        g = Ootfa_Box(g, 19, 17, 282, 206, 0xC49B58);
        g = Ootfa_Box(g, 21, 19, 278, 202, 0x0B2130);
        g = Ootfa_Box(g, 29, 50, 262, 1, 0x467883);
        g = Ootfa_Box(g, 29, 187, 262, 1, 0x467883);
        for (i=0; i<4; i++)
            g = Ootfa_Box(g, 229-66*i, 45, 60, 3, sAtPage == i ? 0xF9CF78 : 0x294555);
        for (i=0; i<5; i++) {
            y = 55+26*i;
            g = Ootfa_Box(g, 29, y, 262, 24, sAtPage < 2 && i == sAtRow ? 0x136475 : 0x112F43);
            if (sAtPage < 2 && i == sAtRow) g = Ootfa_Box(g, 287, y, 4, 24, 0xF9CF78);
        }
        if (sAtPage == 0) {
            g = Ootfa_Box(g, 36, 87, 12, 12, 0xEFE9D4);
            g = Ootfa_Box(g, 37, 88, 10, 10, paint[gAt[AT_TUNIC]]);
        }
    } else {
        g = Ootfa_Box(g, 19, 18, 130, 22, 0xD4B479);
        g = Ootfa_Box(g, 20, 19, 128, 20, 0x102C3F);
    }
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++, G_TF_POINT);
    gDPSetCombineLERP(g++, 0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0, 0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
    if (!gAtOpen) {
        g = Atelier_Center(g, &sFaAtHelp[options ? 1 : 0], 84, 29, 0xFFF1CD);
    } else {
        for (i=0; i<4; i++)
            g = Atelier_Center(g,&sFaAtTab[i],259-66*i,33,i==sAtPage ? 0xFFDA8B : 0xB9DCE5);
        for (i=0; i<5; i++) {
            y = 67+26*i;
            k = sAtPage*5+i;
            if (sAtPage < 2) {
                t = &sFaAtRow[k];
                g = Ootfa_Label(g, t, 280-t->ink, y, 0xF5F7FF);
                g = Atelier_Center(g,&sFaAtValue[offsets[k]+gAt[k]],103,y,gAt[k]?0x84FFD4:0xCADCE7);
            } else {
                g = Atelier_Center(g,&sFaAtInfo[k-10],160,y,0xFFF2D8);
            }
        }
        g = Atelier_Center(g,&sFaAtHelp[2],160,203,0xFFDA8B);
    }
    gDPPipeSync(g++);
    return g;
}
