static Gfx* Hub_Center(Gfx* g, const FaLabel* t, s32 x, s32 y, u32 color) {
    return Ootfa_Label(g, t, x-t->ink/2, y, color);
}

Gfx* Atelier_Draw(Gfx* g) {
    static const u32 paint[] = {0x236A25,0x181C2C,0xE0E3F7,0x59279A,0x10A49B,0xE8991B,0xC62466};
    s32 page = sHubPage;
    s32 group = page/HUB_TABS;
    s32 count = Hub_Count(page);
    s32 step = 132/count;
    s32 row = page < HUB_GUIDE ? sHubRows[page] : -1;
    s32 i, y;
    g = Gfx_SetupDL_39(g);
    gDPPipeSync(g++);
    gDPSetCycleType(g++, G_CYC_1CYCLE);
    gDPSetRenderMode(g++, G_RM_CLD_SURF, G_RM_CLD_SURF2);
    gDPSetCombineMode(g++, G_CC_PRIMITIVE, G_CC_PRIMITIVE);
    g = Ootfa_Box(g, 19, 14, 282, 212, 0xC49B58);
    g = Ootfa_Box(g, 21, 16, 278, 208, 0x0B2130);
    for (i=0; i<HUB_TABS; i++)
        g = Ootfa_Box(g, 229-66*i, 43, 60, 3, page%HUB_TABS == i ? 0xF9CF78 : 0x294555);
    for (i=0; i<count; i++) {
        y = 51+step*i;
        g = Ootfa_Box(g, 29, y, 262, step-2, i == row ? 0x136475 : 0x112F43);
        if (i == row) g = Ootfa_Box(g, 287, y, 4, step-2, 0xF9CF78);
    }
    if (!page) {
        g = Ootfa_Box(g, 36, 77, 12, 12, 0xEFE9D4);
        g = Ootfa_Box(g, 37, 78, 10, 10, paint[gAt[AT_TUNIC]]);
    }
    for (i=0; i<3; i++)
        g = Ootfa_Box(g, 176-21*i, 188, 12, 3, group==i ? 0xF9CF78 : 0x416473);
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++, G_TF_POINT);
    gDPSetCombineLERP(g++, 0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0, 0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
    for (i=0; i<HUB_TABS; i++)
        g = Hub_Center(g, &sFaHubTab[group*HUB_TABS+i], 259-66*i, 31,
                       page%HUB_TABS==i ? 0xFFDA8B : 0xB9DCE5);
    for (i=0; i<count; i++) {
        y = 50+step*i+step/2;
        if (page < HUB_GUIDE) {
            const HubSetting* item = &sHubItems[sHubStart[page]+i];
            s32 value = Hub_Value(item);
            const FaLabel* name = item->name ? item->name : &sFaRows[item->key];
            const FaLabel* label = item->values ? &item->values[value] : &sFaValues[Ootfa_Value(item->key)];
            g = Ootfa_Label(g, name, 280-name->ink, y, 0xF5F7FF);
            g = Hub_Center(g, label, 94, y, value ? 0x84FFD4 : 0xCADCE7);
        } else {
            g = Hub_Center(g, &sFaAtInfo[(page-HUB_GUIDE)*5+i], 160, y, 0xFFF2D8);
        }
    }
    g = Hub_Center(g, &sFaHubHelp[page>=HUB_GUIDE], 160, 207, 0xFFDA8B);
    gDPPipeSync(g++);
    return g;
}
