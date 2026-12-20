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

static u8 sNxShelf,sNxSlot,sNxFocus;
static void Nx_ChooseBadge(u16 press) {
    if (press & (BTN_B|BTN_START)) sNxShelf=0;
    else if (press & (BTN_L|BTN_R|BTN_DUP|BTN_DDOWN)) {
        sNxSlot=(sNxSlot+((press & (BTN_L|BTN_DUP))?2:1))%3;
        sNxFocus=0;
    } else if (press & (BTN_DLEFT|BTN_DRIGHT|BTN_A)) {
        sNxFocus=(sNxFocus+((press & BTN_DLEFT)?8:1))%9;
    } else return;
    SFX_PLAY_CENTERED(NA_SE_SY_FSEL_CURSOR);
}
