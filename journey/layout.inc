// Each page is a permutation of the native eight slots. No item or inventory pointers.
static u8 sNxOrderWheel[3][8];
static u8 sNxAnchor;

static s32 Nx_Index(s32 pos) {
    return (pos + gNx[NX_ROTATE] - 1) & 7;
}

static s32 Nx_Slot(s32 page,s32 pos) {
    u8 key;
    if (!gNx[NX_ROTATE]) return pos;
    pos=Nx_Index(pos);
    key=sNxOrderWheel[page][pos];
    return key ? key-1 : pos;
}

static void Nx_Layout(s32 page,s32 pos) {
    u8* order=sNxOrderWheel[page];
    s32 src, dst;
    if (!gNx[NX_ROTATE] || pos<0 || pos>=8) {
        sNxAnchor=0;
        return;
    }
    if (!sNxAnchor) {
        sNxAnchor=pos+1;
        return;
    }
    src=Nx_Index(sNxAnchor-1);
    dst=Nx_Index(pos);
    if (src!=dst) {
        u8 temp=order[src] ? order[src] : src+1;
        order[src]=order[dst] ? order[dst] : dst+1;
        order[dst]=temp;
    }
    sNxAnchor=0;
}

void Nx_ClearLayout(void) {
    s32 page,i;
    for(page=0;page<3;page++)
        for(i=0;i<8;i++) sNxOrderWheel[page][i]=0;
    sNxAnchor=0;
}
