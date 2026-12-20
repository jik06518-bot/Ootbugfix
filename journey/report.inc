#include "nx_progress.h"
#include "nx_status.inc"
static s32 Nx_Pop(u32 bits) {
    s32 n=0;
    while (bits) { bits &= bits-1; n++; }
    return n;
}
static Gfx* Nx_Report(FileSelectState* fs, Gfx* g) {
    s32 file, detail, i, y, score, hearts, skulls, v;
    const Save* save;
    const FaLabel* t;
    u32 q;
    s32 values[6];
    if (!gNx[NX_REPORT] || gAtOpen) return g;
    detail=fs->menuMode==FS_MENU_MODE_CONFIG && fs->configMode==CM_MAIN_MENU &&
           (fs->state.input[0].cur.button & BTN_CUP);
    if (!detail && !(fs->menuMode==FS_MENU_MODE_SELECT && fs->selectMode==SM_CONFIRM_FILE)) return g;
    file=detail ? fs->buttonIndex : fs->selectedFileIndex;
    if (file<0 || file>2 || !SLOT_OCCUPIED((&fs->sramCtx),file)) return g;
    save=(const Save*)(fs->sramCtx.readBuff+gSramSlotOffsets[file]);
    q=save->info.inventory.questItems;
    hearts=save->info.playerData.healthCapacity/16;
    skulls=save->info.inventory.gsTokens;
    if (hearts<3 || hearts>20 || skulls<0 || skulls>100) return g;
    score=hearts-3+skulls+Nx_Pop(q & 0x7FFFFF);
    values[0]=score*100/140;
    values[1]=Nx_Pop(q & 0x1C003F);
    values[2]=Nx_Pop(q & 0x3FFC0);
    values[3]=skulls;
    values[4]=hearts;
    values[5]=save->info.playerData.deaths;
    g=Gfx_SetupDL_39(g);
    gDPPipeSync(g++);
    gDPSetCycleType(g++,G_CYC_1CYCLE);
    gDPSetRenderMode(g++,G_RM_CLD_SURF,G_RM_CLD_SURF2);
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    y=detail ? 35 : 140;
    g=Ootfa_Box(g,117,y-5,171,detail?166:58,0xC49B58);
    g=Ootfa_Box(g,118,y-4,169,detail?164:56,0x0B2130);
    g=Ootfa_Box(g,126,y+18,150,3,0x284854);
    if (values[0]) g=Ootfa_Box(g,126,y+18,values[0]*150/100,3,0x65D6B2);
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++,G_TF_POINT);
    gDPSetCombineLERP(g++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
    for (i=0;i<(detail?6:1);i++) {
        s32 line=y+7+i*19+(i?6:0);
        s32 x=159;
        t=&sFaStat[i];
        g=Ootfa_Label(g,t,277-t->ink,line,i ? 0xD6EAF1:0xFFDA8B);
        v=values[i];
        do {
            g=Ootfa_Label(g,&sFaNum[v%10],x,line,0x84FFD4);
            x-=8; v/=10;
        } while (v>0 && x>=123);
    }
    t=&sFaStat[6+!!save->linkAge];
    g=Ootfa_Label(g,t,277-t->ink,y+(detail?128:36),0xCFECFF);
    if (gNx[NX_HINT]) {
        t=&sFaGoal[Nx_Goal(q,save->linkAge)];
        g=Ootfa_Label(g,t,detail ? 277-t->ink : 126,y+(detail?148:36),0xFFDA8B);
    }
    return g;
}
