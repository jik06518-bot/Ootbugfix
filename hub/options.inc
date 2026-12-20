// File-select overlay. Each setting refers to its existing live value.
// A null pointer with a label is a cheat, a null label is a native option.
typedef struct {
    const FaLabel* name;
    const FaLabel* values;
    u8* live;
    u8 count;
    u8 key;
} HubSetting;

#define HUB_BYTE(label, list, target, n) { &(label), &(list), &(target), n, 0 }
#define HUB_AT(index, base, n) HUB_BYTE(sFaAtRow[index], sFaAtValue[base], gAt[index], n)
#define HUB_CHEAT(i) { &sFaHubCheat[i], sFaAtValue, NULL, 2, i }
#define HUB_OPTION(i) { NULL, NULL, NULL, (i)==3 ? 3 : 2, i }
#define HUB_TUNE(i, base, n) HUB_BYTE(sFaHubTune[i], sFaHubValue[base], gOotfaTune[i], n)
#define HUB_SWITCH(i, target) HUB_BYTE(sFaHubRow[i], sFaAtValue[0], target, 2)
enum { HUB_PAGES = 12, HUB_TABS = 4, HUB_GUIDE = 10 };
static const HubSetting sHubItems[] = {
    HUB_AT(AT_MODEL,2,5), HUB_AT(AT_TUNIC,7,7), HUB_AT(AT_TRAIL,14,4),
    HUB_AT(AT_CAST,0,2), HUB_AT(AT_FOREST,0,2),
    HUB_BYTE(sFaHubRow[0],sFaAtValue[14],gFaBlade,4),

    HUB_AT(AT_WHEEL,0,2), HUB_AT(AT_PAD,0,2), HUB_AT(AT_CHEATS,0,2),
    HUB_AT(AT_RUN,0,2), HUB_AT(AT_JUMP,0,2),

    HUB_CHEAT(0), HUB_CHEAT(1), HUB_CHEAT(2), HUB_CHEAT(3),
    HUB_CHEAT(4), HUB_CHEAT(5), HUB_CHEAT(6), HUB_CHEAT(7),

    HUB_OPTION(15), HUB_OPTION(16), HUB_OPTION(17), HUB_OPTION(18), HUB_OPTION(19),

    HUB_TUNE(FA_LOOK_X,0,3), HUB_TUNE(FA_LOOK_Y,0,3),
    HUB_BYTE(sFaHubTune[FA_MIRROR], sFaAtValue[0], gOotfaTune[FA_MIRROR], 2),
    HUB_TUNE(FA_DEADZONE,3,3), HUB_OPTION(9),

    HUB_TUNE(FA_BUTTON_DIM,6,4), HUB_TUNE(FA_MAP_DIM,6,3), HUB_OPTION(4),
    HUB_SWITCH(1,gFaAssist[FA_MOBILE]), HUB_SWITCH(2,gFaAssist[FA_QUIET]),

    HUB_OPTION(2), HUB_OPTION(3), HUB_SWITCH(3,gFaRead),
    HUB_BYTE(sFaHubRow[4],sFaHubValue[10],gFaPageSpeed,3),

    HUB_OPTION(10), HUB_OPTION(11), HUB_OPTION(12), HUB_OPTION(13), HUB_OPTION(14),
    HUB_BYTE(sFaHubRow[5],sFaHubValue[13],gFaAssist[FA_DAMAGE],4),

    HUB_OPTION(5), HUB_OPTION(6), HUB_OPTION(7), HUB_OPTION(8), HUB_SWITCH(6,gFaAssist[FA_FISH]),
};
static const u8 sHubStart[] = { 0,6,11,15,19,24,29,34,38,44,sizeof(sHubItems)/sizeof(sHubItems[0]) };
static u8 sHubPage, sHubRows[HUB_GUIDE];

static s32 Hub_Count(s32 page) {
    return page < HUB_GUIDE ? sHubStart[page+1]-sHubStart[page] : 5;
}

static s32 Hub_Value(const HubSetting* item) {
    if (item->live) return *item->live;
    if (item->name) return (gOotfaCheats >> item->key) & 1;
    return Ootfa_Value(item->key) - (item->key==2 ? 6 : item->key==3 ? 8 : 11);
}

static void Hub_Change(const HubSetting* item, s32 reverse) {
    u8* v = item->live;
    if (!item->name) {
        Ootfa_Adjust(item->key, reverse ? -1 : 1);
    } else if (!v) {
        gOotfaCheats ^= 1 << item->key;
    } else {
        *v = (*v + (reverse ? item->count-1 : 1)) % item->count;
        if (v == &gAt[AT_PAD] && *v) gAt[AT_WHEEL] = 1;
        if (v == &gAt[AT_WHEEL] && !*v) gAt[AT_PAD] = 0;
    }
}

void Atelier_Open(void) {
    gAtOpen = true;
    sHubPage = 0;
}

void Atelier_Input(Input* input, s32 x, s32 y) {
    u16 press = input->press.button;
    s32 count = Hub_Count(sHubPage);
    if (!press) {
        if (ABS(y)>30) press = y>0 ? BTN_DUP : BTN_DDOWN;
        else if (ABS(x)>30) press = x>0 ? BTN_DRIGHT : BTN_DLEFT;
    }
    input->press.button = 0;
    if (press & (BTN_B | BTN_START)) {
        gAtOpen = false;
        SFX_PLAY_CENTERED(NA_SE_SY_FSEL_CLOSE);
        return;
    }
    if (press & BTN_Z) {
        sHubPage = ((sHubPage/HUB_TABS+1)*HUB_TABS) % HUB_PAGES;
    } else if (press & (BTN_L | BTN_R)) {
        sHubPage = (sHubPage + ((press & BTN_R) ? 1 : HUB_PAGES-1)) % HUB_PAGES;
    } else if (sHubPage < HUB_GUIDE) {
        u8* row = &sHubRows[sHubPage];
        if (press & (BTN_DDOWN | BTN_DUP)) {
            *row = (*row + ((press & BTN_DUP) ? count-1 : 1)) % count;
        } else if (press & (BTN_A | BTN_DLEFT | BTN_DRIGHT)) {
            Hub_Change(&sHubItems[sHubStart[sHubPage] + *row], press & BTN_DLEFT);
        } else return;
    } else return;
    SFX_PLAY_CENTERED(NA_SE_SY_FSEL_CURSOR);
}
