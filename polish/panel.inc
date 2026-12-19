#include "ootfa_polish_labels.inc"
#define FA_LIVE_ROWS 7
static u8* Fa_Value(s32 row) {
    switch (row) {
        case 0: return &gFaBlade;
        case 1: return &gFaPageSpeed;
        case 2: return &gFaRead;
        case 3: return &gAt[AT_PAD];
        case 4: return &gAt[AT_CHEATS];
        case 5: return &gAt[AT_RUN];
        default: return &gAt[AT_JUMP];
    }
}

static void Fa_Change(s32 row, s32 reverse) {
    u8* value = Fa_Value(row);
    s32 n = row == 0 ? 4 : row == 1 ? 3 : 2;
    *value = (*value + (reverse ? n-1 : 1)) % n;
    if (row==3 && *value) gFaAssist[FA_TAP] = 1;
    if (row==4 && !*value) gAtMuted = 0;
}
