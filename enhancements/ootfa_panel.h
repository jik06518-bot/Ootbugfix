#ifndef OOTFA_PANEL_H
#define OOTFA_PANEL_H
typedef struct {
    const u64* pixels;
    u8 width, height, ink;
} FaLabel;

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

#endif
