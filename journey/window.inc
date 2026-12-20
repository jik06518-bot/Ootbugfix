// The original file-select display lists have drawn the rotating window.
// Reuse its nameplate, button halo and pulse without accessing another segment.
static Gfx* Nx_Ink(Gfx* g) {
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++,G_TF_POINT);
    gDPSetCombineLERP(g++,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0,0,0,0,PRIMITIVE,TEXEL0,0,PRIMITIVE,0);
    return g;
}

static Gfx* Nx_Begin(Gfx* g) {
    g=Gfx_SetupDL_39(g);
    gDPPipeSync(g++);
    gDPSetCycleType(g++,G_CYC_1CYCLE);
    gDPSetRenderMode(g++,G_RM_CLD_SURF,G_RM_CLD_SURF2);
    return Nx_Ink(g);
}

static Gfx* Nx_Halo(Gfx* g,FileSelectState* fs,s32 x,s32 y,s32 w,s32 h) {
    gDPPipeSync(g++);
    gDPSetTextureFilter(g++,G_TF_BILERP);
    gDPSetPrimColor(g++,0,0,fs->highlightColor[0],fs->highlightColor[1],
                    fs->highlightColor[2],fs->highlightColor[3]);
    gDPLoadTextureBlock(g++,gFileSelBigButtonHighlightTex,G_IM_FMT_I,G_IM_SIZ_8b,72,24,0,
                        G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
    gSPTextureRectangle(g++,x*4,y*4,(x+w)*4,(y+h)*4,G_TX_RENDERTILE,0,0,73728/w,24576/h);
    return Nx_Ink(g);
}

static Gfx* Nx_Plate(Gfx* g,FileSelectState* fs,s32 x,s32 y,s32 w) {
    gDPPipeSync(g++);
    gDPSetCombineMode(g++,G_CC_MODULATEIA_PRIM,G_CC_MODULATEIA_PRIM);
    gDPSetPrimColor(g++,0,0,fs->windowColor[0],fs->windowColor[1],fs->windowColor[2],fs->windowAlpha);
    gDPLoadTextureBlock(g++,gFileSelNameBoxTex,G_IM_FMT_IA,G_IM_SIZ_16b,108,16,0,
                        G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
    gSPTextureRectangle(g++,x*4,(y-8)*4,(x+w)*4,(y+8)*4,G_TX_RENDERTILE,0,0,110592/w,1024);
    return Nx_Ink(g);
}

static Gfx* Nx_Text(Gfx* g,const FaLabel* t,s32 x,s32 y,s32 limit,u32 color) {
    s32 w=t->ink<limit?t->ink:limit;
    if (t->ink<=limit) return Hub_Center(g,t,x,y,color);
    x-=w/2; y-=t->height/2;
    gDPSetPrimColor(g++,0,0,color>>16,(color>>8)&255,color&255,255);
    gDPLoadTextureBlock_4b(g++,t->pixels,G_IM_FMT_I,t->width,t->height,0,G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
    gSPTextureRectangle(g++,x*4,y*4,(x+w)*4,(y+t->height)*4,G_TX_RENDERTILE,0,0,(t->ink*1024)/w,1024);
    return g;
}

static Gfx* Nx_Options(FileSelectState* fs,Gfx* g) {
    static const u32 paint[] = {0x236A25,0x181C2C,0xE0E3F7,0x59279A,0x10A49B,0xE8991B,0xC62466};
    s32 page=sHubPage, count=Hub_Count(page), step=96/count;
    s32 row=page<HUB_GUIDE ? sHubRows[page] : -1;
    s32 i,y;
    g=Nx_Begin(g);
    g=Nx_Text(g,&sFaNxTab[page],224,52,84,0xF5F7FF);
    g=Nx_Text(g,&sFaShelf[0],98,52,90,0xA7D7FF);
    for (i=0;i<count;i++) {
        y=69+step*i+step/2;
        if (page<HUB_GUIDE) {
            const HubSetting* item=&sHubItems[sHubStart[page]+i];
            s32 value=Hub_Value(item);
            const FaLabel* name=item->name ? item->name : &sFaRows[item->key];
            const FaLabel* label=item->values ? &item->values[value] : &sFaValues[Ootfa_Value(item->key)];
            g=Nx_Plate(g,fs,148,y,119);
            if (i==row) g=Nx_Halo(g,fs,46,y-11,105,22);
            g=Nx_Text(g,name,207,y,110,0xF3F6FF);
            g=Nx_Text(g,label,98,y,84,i==row?0xD4FFFF:0x9CC8FF);
            if (sNxStars[sHubStart[page]+i]) g=Hub_Center(g,&sFaShelf[7],142,y,0xFFDE80);
        } else g=Nx_Text(g,&sFaAtInfo[(page-HUB_GUIDE)*5+i],160,y,207,0xE4EEFF);
    }
    if (!page) {
        gDPPipeSync(g++);
        gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
        g=Ootfa_Box(g,55,89,9,9,0xD8F2FF);
        g=Ootfa_Box(g,56,90,7,7,paint[gAt[AT_TUNIC]]);
        g=Nx_Ink(g);
    }
    if (page<HUB_GUIDE) {
        s32 k=sHubStart[page]+row;
        const HubSetting* item=&sHubItems[k];
        if (sNxDefault && (page==7 || page==11)) {
            const FaLabel* sample=&sFaHelpKey[3];
            s32 width;
            sNxPreview=(sNxPreview+1)%160;
            width=sNxPreview*(FA_ENABLED(FA_FAST_TEXT)?5:2);
            if (width>sample->ink) width=sample->ink;
            gDPSetScissor(g++,G_SC_NON_INTERLACE,242-(width?width:1),169,242,190);
            g=Ootfa_Label(g,sample,242-sample->ink,179,FA_VIEW(FA_INK)?0xFFF9E6:0xCCDDFF);
            gDPSetScissor(g++,G_SC_NON_INTERLACE,0,0,320,240);
            if (gFaRead && width==sample->ink) g=Hub_Center(g,&sFaHelpKey[4],83,179,0xF9CF78);
        } else if (sNxDefault) {
            s32 val=Nx_Default(item);
            const FaLabel* t=item->values ? &item->values[val] :
                &sFaValues[(item->key==2 ? 6 : item->key==3 ? 8 : 11)+val];
            g=Hub_Center(g,&sFaHelpKey[0],211,179,0xDBEAFF);
            g=Hub_Center(g,t,106,179,0xA0FFFF);
        } else g=Nx_Text(g,&sFaTip[k],160,179,206,0xDBEAFF);
    } else {
        s32 key=page==HUB_GUIDE?5:6;
        if (sNxDefault) key=page==HUB_GUIDE?7:8;
        g=Nx_Text(g,&sFaHelpKey[key],160,179,206,0xDBEAFF);
    }
    g=Hub_Center(g,&sFaHubHelp[page>=HUB_GUIDE],160,212,0x62FFFF);
    gDPPipeSync(g++);
    return g;
}
