// The pause menu shares memory with the player overlay, never with file select.
#include "classic_journal.inc"
s32 Classic_LogCell(s32 i);
#include "sClassicFrame.inc"
#include "sClassicHalo.inc"
#include "sClassicPlate.inc"
static u8 sClassicPulse;

static Gfx* Classic_Frame(Gfx* g) {
    s32 i;
    s32 mobile=gFaAssist[FA_MOBILE];
    g=Nx_Begin(g);
    // File select normally sits over a dark sky. Dim bright rooms too, including
    // the floor behind the control legend. Never change the world or HUD alpha.
    gDPSetRenderMode(g++,G_RM_XLU_SURF,G_RM_XLU_SURF2);
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    gDPSetPrimColor(g++,0,0,3,7,16,mobile?228:196);
    gDPFillRectangle(g++,0,0,320,240);
    gDPPipeSync(g++);
    gDPSetRenderMode(g++,G_RM_CLD_SURF,G_RM_CLD_SURF2);
    gDPSetTextureFilter(g++,G_TF_BILERP);
    gDPSetCombineMode(g++,G_CC_MODULATEIA_PRIM,G_CC_MODULATEIA_PRIM);
    gDPSetPrimColor(g++,0,0,mobile?62:100,mobile?101:150,mobile?176:255,255);
    for (i=0;i<4;i++) {
        s32 y=22+46*i;
        gDPLoadTextureBlock(g++,sClassicFrame+300*i,G_IM_FMT_IA,G_IM_SIZ_8b,120,20,0,
                            G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
        gSPTextureRectangle(g++,28*4,y*4,292*4,(y+46)*4,G_TX_RENDERTILE,0,0,465,445);
    }
    return Nx_Ink(g);
}

static Gfx* Classic_Rows(Gfx* g,s32 rows) {
    s32 i;
    s32 phase=(sClassicPulse++ & 31);
    s32 y=64+sFaChoice*16;
    if (phase>16) phase=32-phase;
    if (gFaAssist[FA_QUIET]) phase=9;
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++,G_TF_BILERP);
    gDPSetPrimColor(g++,0,0,155,255,255,106+phase*6);
    gDPLoadTextureBlock(g++,sClassicHalo,G_IM_FMT_I,G_IM_SIZ_8b,72,24,0,
                        G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
    gSPTextureRectangle(g++,41*4,(y-10)*4,144*4,(y+10)*4,G_TX_RENDERTILE,0,0,716,1229);
    gDPPipeSync(g++);
    gDPSetCombineMode(g++,G_CC_MODULATEIA_PRIM,G_CC_MODULATEIA_PRIM);
    gDPSetPrimColor(g++,0,0,100,150,255,255);
    gDPLoadTextureBlock(g++,sClassicPlate,G_IM_FMT_IA,G_IM_SIZ_16b,108,16,0,
                        G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
    for (i=0;i<rows;i++) {
        y=56+16*i;
        gSPTextureRectangle(g++,145*4,y*4,276*4,(y+16)*4,G_TX_RENDERTILE,0,0,844,1024);
    }
    return Nx_Ink(g);
}

static Gfx* Ootfa_DrawCheats(Gfx* g) {
    static const u32 swatch[]={0xFFFFFF,0x181C2C,0xE0E3F7,0x59279A,0x10A49B,0xE8991B,0xC62466};
    const FaLabel *label,*name;
    s32 rows=Ootfa_PanelRows();
    s32 tab=sFaQuickTab;
    s32 i;
    u32 selected=FA_ENABLED(FA_CONTRAST)?0xFFDA65:0xE2FFFF;
    g=Classic_Frame(g);
    if (gNxJournal) {
        g=Nx_Text(g,&sFaNxLog[2+Nx_LogMark()],160,38,215,selected);
        if (Nx_LogMark()) {
            s32 pins=0;
            gDPPipeSync(g++);
            gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
            for (i=0;i<8;i++) {
                s32 x=240-25*i;
                s32 status=Classic_LogCell(i);
                g=Ootfa_Box(g,x,55,20,3,status&2?0x9EFFFF:status?0x668BB8:0x253B58);
                if (status&2) g=Ootfa_Box(g,x+7,59,6,2,0xCAFFFF);
                if (status&4) {
                    pins++;
                    g=Ootfa_Box(g,x+7,51,6,3,0xFFD470);
                }
            }
            g=Nx_Ink(g);
            if (pins==8) g=Nx_Text(g,sFaFullLog,160,192,220,0xFFD470);
            else {
                g=Nx_Text(g,&sFaLogHelp[0],218,192,119,0xFFD470);
                g=Nx_Text(g,&sFaLogHelp[1],100,192,105,0xD8EDFF);
            }
        }
        g=Nx_Text(g,&sFaNxLog[5],160,217,240,0x75FFFF);
        return Nx_LogDraw(g);
    }
    g=Classic_Rows(g,rows);
    label=tab==5 ? sFaLiveTitle : &sFaCheatTitle[tab?tab+1:0];
    g=Nx_Text(g,label,218,38,111,0xF5FAFF);
    for (i=0;i<FA_PAGES;i++) {
        g=Nx_Text(g,&sFaNxIcon[i],143-17*i,38,13,i==tab?selected:0x89B3E6);
    }
    for (i=0;i<rows;i++) {
        s32 value;
        s32 y=64+i*16;
        if (tab==5) {
            value=*Fa_Value(i);
            name=&sFaLiveRow[i];
            label=i==0 ? &sFaCheatValues[value?21+value:2] :
                  i==1 ? &sFaFlip[value] : &sFaCheatValues[value];
        } else {
            if (tab==4) value=sFaExtraValue[i][gFaAssist[i]];
            else if (tab==3) value=sFaTuneValues[i][gOotfaTune[i]];
            else if (tab) value=Ootfa_QuickValue(9*(tab-1)+i);
            else value=i==8 ? 2+gOotfaOutfit : FA_CHEAT(1<<i);
            name=&sFaCheatRows[(tab==4 ? 27+FA_TUNE_COUNT : 9*tab)+i];
            label=&sFaCheatValues[value];
        }
        g=Nx_Text(g,name,215,y,113,0xF5F8FF);
        g=Nx_Text(g,label,94,y,80,sFaChoice==i?selected:value==1?0x9CFFE4:0xB6D9FF);
    }
    if (tab==5) g=Nx_Text(g,&sFaLiveHint[sFaChoice],160,181,217,0xD8EDFF);
    else if (tab>=3) g=Nx_Text(g,&sFaTuneHint[(tab-3)*FA_TUNE_COUNT+sFaChoice],160,181,217,0xD8EDFF);
    for (i=0;i<4;i++) {
        label=&sFaCheatHelp[i==2 && tab?4:i];
        g=Nx_Text(g,label,253-i*62,216,60,0x81FFFF);
    }
    if (gNx[NX_LOG]) g=Nx_Text(g,&sFaNxLog[1],160,231,124,0xDBEFFF);
    gDPPipeSync(g++);
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    if (!tab && gOotfaOutfit) {
        g=Ootfa_Box(g,49,188,9,9,0xF5FAFF);
        g=Ootfa_Box(g,50,189,7,7,swatch[gOotfaOutfit]);
    }
    if (sFaResetHold) {
        g=Ootfa_Box(g,280-15*sFaResetHold,203,15*sFaResetHold,3,
                    sFaResetHold==FA_RESET_TIME?0x70F0AD:0xFFB151);
    }
    gDPPipeSync(g++);
    return g;
}
