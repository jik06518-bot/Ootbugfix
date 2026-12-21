    // Four RTL cells. Show the wallet projection only for a known shelf price.
    // Don't run canBuyFunc here: its eligibility checks belong to the game.
    g=Gfx_SetupDL_39(g);
    gDPPipeSync(g++);
    gDPSetCycleType(g++,G_CYC_1CYCLE);
    gDPSetRenderMode(g++,G_RM_CLD_SURF,G_RM_CLD_SURF2);
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    g=Ootfa_Box(g,slot>=0?20:54,24,slot>=0?280:212,24,0x0B2130);
    {
        s32 start=slot>=0?23:57;
        s32 i=slot>=0?0:1;
        s32 x=start;
        s32 shortfall=price>rupees;
        u32 accent=shortfall?0xFF917C:0x9DEFC6;
        if (slot>=0) {
            g=Ootfa_Box(g,x+67,29,1,14,0x386075);
            x+=69;
        }
        g=Ootfa_Box(g,x+67,29,1,14,0x386075);
        g=Ootfa_Box(g,x+136,29,1,14,0x386075);
        gDPPipeSync(g++);
        gDPSetCombineLERP(g++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
        for (x=start;i<4;i++,x+=69) {
            const FaLabel* label;
            s32 value;
            u32 color;
            if (!i) {
                label=&sFaShop[2];
                value=gSaveContext.save.info.inventory.ammo[slot];
                if (value<0) value=0;
                color=0xFFE0A6;
            } else if (i==1) {
                if (!shortfall && k==SI_HYLIAN_SHIELD && GET_INFTABLE(INFTABLE_76)) {
                    g=Ootfa_Label(g,&sFaBalance[2],x+33-sFaBalance[2].ink/2,36,0xFFDA8B);
                    continue;
                }
                label=&sFaBalance[shortfall];
                value=shortfall?price-rupees:rupees-price;
                color=accent;
            } else if (i==2) {
                label=&sFaShop[1];
                value=rupees;
                color=0xDAF3FF;
            } else {
                label=&sFaShop[0];
                value=price;
                color=accent;
            }
            g=Ootfa_Label(g,label,x+64-label->ink,36,i==1?accent:0xF9E7C4);
            g=Nx_ShopNumber(g,x+26,value,color);
        }
    }
    return g;
}
