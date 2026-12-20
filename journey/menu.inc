static u8 sNxStars[49+NX_COUNT], sNxDefault;
static u16 sNxPreview;

static s32 Nx_Default(const HubSetting* t) {
    if (t->name) return 0;
    if (t->key>=15) return (FA_VIEW_DEFAULT >> (t->key-15)) & 1;
    return (FA_DEFAULT & sFaFlags[t->key])!=0;
}

static void Nx_SeekStar(void) {
    s32 i, p, k;
    s32 count=sizeof(sHubItems)/sizeof(sHubItems[0]);
    k=sHubPage < HUB_GUIDE ? sHubStart[sHubPage]+sHubRows[sHubPage] : count-1;
    for (i=0;i<count;i++) {
        k=(k+1)%count;
        if (sNxStars[k]) {
            for(p=0;p<HUB_GUIDE;p++) {
                if (k<sHubStart[p+1]) {
                    sHubPage=p;
                    sHubRows[p]=k-sHubStart[p];
                    return;
                }
            }
        }
    }
}
