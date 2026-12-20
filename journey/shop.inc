#include "ootfa_panel.h"
#include "nx_shop_labels.inc"
static Gfx* Nx_ShopNumber(Gfx* g,s32 right,s32 v,u32 color) {
    do {
        right-=8;
        g=Ootfa_Label(g,&sFaPrice[v%10],right,36,color);
        v/=10;
    } while (v>0);
    return g;
}

static Gfx* Nx_Shop(EnOssan* shop, Gfx* g) {
    EnGirlA* item;
    s32 slot=-1, k, price, rupees;
    if (shop->cursorIndex>=8 || shop->cursorIndex<0) return g;
    item=shop->shelfSlots[shop->cursorIndex];
    if (!item || !item->actor.update || !item->isInitialized || item->isInvisible || !item->canBuyFunc) return g;
    k=item->actor.params;
    if (k==SI_DEKU_NUTS_5 || k==SI_DEKU_NUTS_10) slot=SLOT_DEKU_NUT;
    if (k==SI_ARROWS_10 || k==SI_ARROWS_30 || k==SI_ARROWS_50) slot=SLOT_BOW;
    if (k==SI_BOMBS_5_R25 || k==SI_BOMBS_10 || (k>=SI_BOMBS_20 && k<=SI_BOMBS_5_R35)) slot=SLOT_BOMB;
    if (k==SI_DEKU_STICK) slot=SLOT_DEKU_STICK;
    if (k>=SI_BOMBCHU_10_1 && k<=SI_BOMBCHU_10_4) slot=SLOT_BOMBCHU;
    if (k==SI_DEKU_SEEDS_30) slot=SLOT_SLINGSHOT;
    price=item->basePrice;
    rupees=gSaveContext.save.info.playerData.rupees;
    if (price<=0 || price>999 || rupees<0 || rupees>999 || shop->actor.params==OSSAN_TYPE_MASK) return g;
    g=Gfx_SetupDL_39(g);
    gDPPipeSync(g++);
    gDPSetCycleType(g++,G_CYC_1CYCLE);
    gDPSetRenderMode(g++,G_RM_CLD_SURF,G_RM_CLD_SURF2);
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    g=Ootfa_Box(g,54,24,212,24,0x0B2130);
    gDPPipeSync(g++);
    gDPSetCombineLERP(g++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
    g=Ootfa_Label(g,sFaShop,224,36,0xFFDA8B);
    g=Nx_ShopNumber(g,219,price,rupees<price?0xFF8973:0x9DEFC6);
    g=Ootfa_Label(g,&sFaShop[1],159,36,0xE2F8FF);
    g=Nx_ShopNumber(g,154,rupees,0x9DEFC6);
    if (slot>=0) {
        s32 n=gSaveContext.save.info.inventory.ammo[slot];
        g=Ootfa_Label(g,&sFaShop[2],88,36,0xE2F8FF);
        g=Nx_ShopNumber(g,83,n<0?0:n,0xFFE0A6);
    }
    return g;
}
