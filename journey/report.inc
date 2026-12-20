#include "nx_progress.h"
#include "nx_status.inc"

static s32 Nx_Pop(u32 bits) {
    s32 n=0;
    while (bits) { bits &= bits-1; n++; }
    return n;
}

static Gfx* Nx_Number(Gfx* g,s32 right,s32 y,s32 n) {
    do {
        right-=8;
        g=Ootfa_Label(g,&sFaNum[n%10],right,y,0xC0FFFF);
        n/=10;
    } while (n>0);
    return g;
}

static s32 Nx_Peek(FileSelectState* fs) {
    return !gAtOpen && gNx[NX_REPORT] && fs->menuMode==FS_MENU_MODE_CONFIG &&
           fs->configMode==CM_MAIN_MENU && (u32)fs->buttonIndex<3 &&
           (fs->state.input[0].cur.button & BTN_CUP);
}

static Gfx* Nx_Emblems(FileSelectState* fs,Gfx* g,u32 quest,s32 hearts,s32 select) {
    s32 i,x,earned;
    if (select>=0) g=Nx_Halo(g,fs,56+23*select,84,24,24);
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++,G_TF_BILERP);
    gDPSetEnvColor(g++,0,0,0,0);
    for (i=0;i<9;i++) {
        x=60+23*i;
        earned=!!(quest & gBitFlags[sQuestItemFlags[i]]);
        gDPPipeSync(g++);
        if (earned) {
            gDPSetCombineMode(g++,G_CC_MODULATEIA_PRIM,G_CC_MODULATEIA_PRIM);
            gDPSetPrimColor(g++,0,0,sQuestItemRed[i],sQuestItemGreen[i],sQuestItemBlue[i],255);
        } else {
            gDPSetCombineLERP(g++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
            gDPSetPrimColor(g++,0,0,116,146,201,158);
        }
        if (i<3) {
            gDPLoadTextureBlock(g++,sQuestItemTextures[i],G_IM_FMT_RGBA,G_IM_SIZ_32b,16,16,0,
                                G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
        } else {
            gDPLoadTextureBlock(g++,sQuestItemTextures[i],G_IM_FMT_IA,G_IM_SIZ_8b,16,16,0,
                                G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
        }
        gSPTextureRectangle(g++,x*4,88*4,(x+16)*4,104*4,G_TX_RENDERTILE,0,0,1024,1024);
    }
    gDPPipeSync(g++);
    gDPSetCombineLERP(g++,PRIMITIVE,ENVIRONMENT,TEXEL0,ENVIRONMENT,TEXEL0,0,PRIMITIVE,0,
                       PRIMITIVE,ENVIRONMENT,TEXEL0,ENVIRONMENT,TEXEL0,0,PRIMITIVE,0);
    gDPSetPrimColor(g++,0,0,255,52,59,255);
    gDPSetEnvColor(g++,60,0,0,255);
    gDPLoadTextureBlock(g++,sHeartTextures[0],G_IM_FMT_IA,G_IM_SIZ_8b,16,16,0,G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
    for (i=0;i<hearts;i++) {
        x=260-i*10;
        gSPTextureRectangle(g++,x*4,125*4,(x+11)*4,136*4,G_TX_RENDERTILE,0,0,1489,1489);
    }
    return Nx_Ink(g);
}

static Gfx* Nx_Report(FileSelectState* fs,Gfx* g) {
    s32 file,detail,i,x,hearts,skulls,score,focus;
    const Save* save;
    const FaLabel* t;
    u32 q;
    if (gAtOpen && !sNxShelf) return Nx_Options(fs,g);
    detail=gAtOpen || Nx_Peek(fs);
    if (!detail && !(gNx[NX_REPORT] && fs->menuMode==FS_MENU_MODE_SELECT && fs->selectMode==SM_CONFIRM_FILE)) return g;
    file=gAtOpen ? sNxSlot : detail ? fs->buttonIndex : fs->selectedFileIndex;
    if ((u32)file>=3) return g;
    g=Nx_Begin(g);
    if (detail) {
        g=Hub_Center(g,&sFaShelf[1],160,52,0xE2EAFF);
        for (i=0;i<3;i++) {
            x=59+i*69;
            gDPPipeSync(g++);
            gDPSetPrimColor(g++,0,0,fs->windowColor[0],fs->windowColor[1],fs->windowColor[2],i==file?255:190);
            gDPLoadTextureBlock(g++,sFileButtonTextures[gSaveContext.language][i],G_IM_FMT_IA,G_IM_SIZ_16b,
                                64,16,0,G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
            gSPTextureRectangle(g++,x*4,69*4,(x+64)*4,85*4,G_TX_RENDERTILE,0,0,1024,1024);
        }
        g=Nx_Halo(g,fs,55+file*69,65,72,24);
        g=Hub_Center(g,&sFaFoot[gAtOpen?0:1],160,212,0x64FFFF);
    }
    if (!SLOT_OCCUPIED((&fs->sramCtx),file)) {
        if (detail) g=Hub_Center(g,&sFaShelf[2],160,128,0xDBEAFF);
        gDPPipeSync(g++);
        return g;
    }
    save=(const Save*)(fs->sramCtx.readBuff+gSramSlotOffsets[file]);
    q=save->info.inventory.questItems;
    hearts=save->info.playerData.healthCapacity/16;
    skulls=save->info.inventory.gsTokens;
    if (hearts<3 || hearts>20 || skulls<0 || skulls>100) return g;
    score=(hearts-3+skulls+Nx_Pop(q & 0x7FFFFF))*100/140;
    if (!detail) {
        g=Nx_Plate(g,fs,150,149,114);
        g=Hub_Center(g,&sFaStat[0],224,149,0xE0EEFF);
        g=Nx_Number(g,188,149,score);
        t=gNx[NX_HINT]?&sFaGoal[Nx_Goal(q,save->linkAge)]:&sFaStat[6+!!save->linkAge];
        g=Hub_Center(g,t,207,168,0xB5DEFF);
    } else {
        focus=gAtOpen ? sNxFocus : -1;
        g=Nx_Emblems(fs,g,q,hearts,focus);
        if (focus>=0) {
            t=(q & gBitFlags[sQuestItemFlags[focus]]) ? &sFaBadge[focus] : &sFaShelf[3];
            g=Hub_Center(g,t,159,115,0xD6E8FF);
        } else {
            g=Hub_Center(g,&sFaStat[6+!!save->linkAge],160,115,0xD6E8FF);
        }
        g=Nx_Plate(g,fs,164,146,106);
        g=Nx_Plate(g,fs,55,146,106);
        g=Hub_Center(g,&sFaStat[0],232,146,0xF5F7FF);
        g=Nx_Number(g,196,146,score);
        g=Hub_Center(g,&sFaStat[2],122,146,0xF5F7FF);
        g=Nx_Number(g,88,146,Nx_Pop(q & 0x3FFC0));
        g=Hub_Center(g,&sFaStat[3],232,163,0xDCEBFF);
        g=Nx_Number(g,196,163,skulls);
        g=Hub_Center(g,&sFaStat[5],126,163,0xDCEBFF);
        g=Nx_Number(g,92,163,save->info.playerData.deaths);
        t=gNx[NX_HINT] ? &sFaGoal[Nx_Goal(q,save->linkAge)] : &sFaStat[6+!!save->linkAge];
        g=Hub_Center(g,t,214,181,0xA6DCFF);
        g=Hub_Center(g,&sFaShelf[4],125,181,0xDCEBFF);
        g=Nx_Number(g,95,181,hearts);
    }
    gDPPipeSync(g++);
    return g;
}
