// A release after the opening chord never counts as a jump or another page.
static u8 sAtL, sAtReady, sAtNotice;
static s32 Wheel_Input(PlayState* play) {
    Input* in = &play->state.input[0];
    u16 pressed = in->press.button;
    u16 cur = in->cur.button;
    s32 sector;
    gAtSprint = gAtJump = 0;
    if (sAtNotice) sAtNotice--;
    if (!Wheel_Allowed(play)) {
        sWheelHold = sAtL = 0;
        return false;
    }
    if (!sWheelHold) {
        if (gFaAssist[FA_TAP] && cur == (BTN_L|BTN_R) && (pressed & (BTN_L|BTN_R))) {
            sAtL = sWheelClear = sWheelPage = sAtReady = 0;
            sWheelHold = WHEEL_OPEN;
            sWheelButton = 2;
            sWheelPick = -1;
            sAtPadTarget = gAt[AT_PAD];
            Wheel_Load(play);
            pressed = 0;
        } else {
            if (gAt[AT_CHEATS] && pressed == BTN_DUP && cur == BTN_DUP) {
                gAtMuted ^= 1;
                sAtNotice = 30;
                SFX_PLAY_CENTERED(gAtMuted ? NA_SE_SY_CANCEL : NA_SE_SY_DECIDE);
                in->press.button = 0;
            }
            if (gAt[AT_RUN] || gAt[AT_JUMP] || gFaAssist[FA_TAP]) {
                if (cur == BTN_L && (sAtL || (pressed & BTN_L))) {
                    if (sAtL < 8) sAtL++;
                    gAtSprint = gAt[AT_RUN] && sAtL >= 7;
                    in->press.button &= ~BTN_L;
                } else {
                    if (sAtL && sAtL < 7 && !cur && gAt[AT_JUMP]) gAtJump = 1;
                    if (sAtL && !cur && !gAt[AT_RUN] && !gAt[AT_JUMP]) in->press.button = BTN_L;
                    sAtL = 0;
                    if (cur == (BTN_Z|BTN_DUP) && (pressed & BTN_DUP)) in->press.button = BTN_L;
                }
            }
            return false;
        }
    }
    if (!(cur & (BTN_L|BTN_R))) sAtReady = true;
    sector = Wheel_Sector(in->cur.stick_x, in->cur.stick_y);
    if (sector >= 0) sWheelPick = sector;
    if (pressed & (BTN_B | BTN_START)) {
        sWheelHold = 0;
    } else if (pressed & BTN_A) {
        Wheel_Equip(play);
        sWheelHold = 0;
    } else {
        if (pressed & BTN_CUP) sWheelClear ^= 1;
        if (sAtReady && (pressed & (BTN_R | BTN_L))) {
            sWheelClear = 0;
            sWheelPick = -1;
            sWheelPage = (sWheelPage + ((pressed & BTN_L) ? 2 : 1)) % 3;
            Wheel_Load(play);
        }
        if (pressed & (BTN_CLEFT|BTN_CDOWN|BTN_CRIGHT)) {
            sAtPadTarget = 0;
            sWheelButton = pressed & BTN_CLEFT ? 1 : pressed & BTN_CDOWN ? 2 : 3;
        } else if (gAt[AT_PAD] && (pressed & (BTN_DLEFT|BTN_DDOWN|BTN_DRIGHT))) {
            sAtPadTarget = 1;
            sWheelButton = pressed & BTN_DLEFT ? 1 : pressed & BTN_DDOWN ? 2 : 3;
        }
    }
    in->press.button = 0;
    return true;
}
