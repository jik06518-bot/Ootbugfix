// Fixed-size session history. Only glyph numbers and coordinates survive.
// Never feed the engine an opcode, a choice, sound or a pointer to a previous scene.
#define NX_PAGES 8
#define NX_GLYPHS 160
typedef struct { u8 g,x,y; } NxGlyph;
typedef struct { u16 id; u8 count,pin; NxGlyph glyphs[NX_GLYPHS]; } NxPage;
static NxPage sNxLog[NX_PAGES];
static u8 sNxOrder[NX_PAGES], sNxUsed, sNxIndex;
static u16 sNxSeen[128], sNxSeenAt;
u8 gNxJournal;

void Nx_LogReset(void) {
    s32 i;
    for (i=0;i<128;i++) sNxSeen[i]=0;
    for (i=0;i<NX_PAGES;i++) sNxLog[i].pin=0;
    sNxSeenAt=sNxUsed=sNxIndex=gNxJournal=0;
}

static s32 Nx_Seen(PlayState* play) {
    u16 id=play->msgCtx.textId;
    s32 i;
    if (!gNx[NX_SEEN] || !id || !Fa_SafePage(play) || sOotfaV6ChoiceCount || sOotfaV6OcarinaHeader) return false;
    for (i=0;i<128;i++) if (sNxSeen[i]==id) return true;
    return false;
}

static void Nx_Archive(PlayState* play) {
    MessageContext* msg=&play->msgCtx;
    NxPage* page;
    s32 i, n, slot, same;
    if ((!gNx[NX_LOG] && !gNx[NX_SEEN]) || !sOotfaV6Active || sOotfaV6DecodeError ||
        !msg->textId || !Fa_SafePage(play) || sOotfaV6ChoiceCount || sOotfaV6OcarinaHeader ||
        msg->textUnskippable || msg->decodedTextLen>OOTFA_V6_DECODED) return;
    if (msg->msgMode==MSGMODE_TEXT_DONE && gNx[NX_SEEN] && !Nx_Seen(play))
        sNxSeen[sNxSeenAt++ & 127]=msg->textId;
    if (!gNx[NX_LOG]) return;
    page=&sNxLog[sNxOrder[0]];
    same=sNxUsed && page->id==msg->textId;
    for (n=i=0;i<msg->decodedTextLen;i++) {
        OotfaV6Position* e=&sOotfaV6Positions[i];
        if (!e->kind) continue;
        if (e->kind!=OOTFA_V6_GLYPH || e->glyph>=OOTFA_V6_GLYPH_COUNT || e->x>239 ||
            e->y>80 || n>=NX_GLYPHS) return;
        if (same && (page->glyphs[n].g!=e->glyph || page->glyphs[n].x!=e->x ||
                     page->glyphs[n].y!=e->y)) same=false;
        n++;
    }
    if (!n || (same && page->count==n)) return;
    if (sNxUsed<NX_PAGES) {
        i=slot=sNxUsed++;
    } else {
        for(i=NX_PAGES-1;i>=0 && sNxLog[sNxOrder[i]].pin;i--) {}
        if (i<0) return;
        slot=sNxOrder[i];
    }
    for (;i>0;i--) sNxOrder[i]=sNxOrder[i-1];
    sNxOrder[0]=slot;
    page=&sNxLog[slot];
    page->id=msg->textId;
    page->count=n;
    page->pin=0;
    for (i=n=0;i<msg->decodedTextLen;i++) {
        OotfaV6Position* e=&sOotfaV6Positions[i];
        if (e->kind!=OOTFA_V6_GLYPH) continue;
        page->glyphs[n].x=e->x;
        page->glyphs[n].y=e->y;
        page->glyphs[n++].g=e->glyph;
    }
}

void Nx_LogInput(u16 press) {
    if (!gNxJournal) { gNxJournal=1; sNxIndex=0; return; }
    if (press & (BTN_B | BTN_START | BTN_CUP | BTN_L)) gNxJournal=0;
    else if (sNxUsed) {
        if (press & (BTN_DLEFT|BTN_DRIGHT))
            sNxIndex=(sNxIndex+((press & BTN_DRIGHT)?sNxUsed-1:1))%sNxUsed;
        if (press & BTN_A) sNxLog[sNxOrder[sNxIndex]].pin^=1;
    }
}

Gfx* Nx_LogDraw(Gfx* gfx) {
    NxPage* page=&sNxLog[sNxOrder[sNxIndex]];
    s32 i;
    if (!sNxUsed) return gfx;
    gDPSetPrimColor(gfx++,0,0,245,243,216,255);
    for (i=0;i<page->count;i++) {
        NxGlyph* e=&page->glyphs[i];
        s32 x=37+e->x, y=71+e->y, size=16, scale=1024;
        if (gNx[NX_SPACING]==1) {
            x=277-((240-e->x)*7+4)/8;
            y=76+(e->y*7+4)/8;
            size=14; scale=1170;
        } else if (gNx[NX_SPACING]==2) {
            s32 row=(s32)e->y+sOotfaV7GlyphRowShift[e->g];
            y+=row/5-8;
        }
        gDPLoadTextureBlock_4b(gfx++,(u8*)sOotfaV6Atlas+e->g*FONT_CHAR_TEX_SIZE,G_IM_FMT_I,16,16,0,
             G_TX_CLAMP,G_TX_CLAMP,0,0,0,0);
        gSPTextureRectangle(gfx++,x*4,y*4,(x+size)*4,(y+size)*4,G_TX_RENDERTILE,0,0,scale,scale);
    }
    return gfx;
}

u8 Nx_LogMark(void) {
    return sNxUsed ? 1+sNxLog[sNxOrder[sNxIndex]].pin : 0;
}
