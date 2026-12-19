// Pad assignments contain inventory slots plus one (zero = unassigned).
// Keep held-item processing in the normal player button state machine.
u8 Atelier_Tool(PlayState* play, s32 slot);

static s32 Atelier_PadItem(PlayState* play, s32 key) {
    if (!gAt[AT_PAD] || key < 0 || key >= 3 || !gAtPad[key]) return ITEM_NONE;
    return Atelier_Tool(play, gAtPad[key]-1);
}

static s32 Atelier_PadHeld(PlayState* play, Player* player) {
    s32 i;
    for (i=0; i<3; i++) {
        if (Player_ItemIsInUse(player, Atelier_PadItem(play,i))) return true;
    }
    return false;
}
