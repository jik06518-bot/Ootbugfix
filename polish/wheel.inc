// A layout holds only bindings, never health, consumables, or the B button.
typedef struct {
    u8 button[3], slot[3], pad[3];
} FaLayout;
static FaLayout sFaBefore, sFaAfter;
static u8 sFaInventory[24], sFaUndo, sFaAge;

static void Fa_Layout(FaLayout* out) {
    ItemEquips* e = &gSaveContext.save.info.equips;
    s32 i;
    for (i=0; i<3; i++) {
        out->button[i] = e->buttonItems[i+1];
        out->slot[i] = e->cButtonSlots[i];
        out->pad[i] = gAtPad[i];
    }
}

static s32 Fa_SameLayout(FaLayout* a, FaLayout* b) {
    s32 i;
    for (i=0; i<3; ++i) {
        if (a->button[i]!=b->button[i] || a->slot[i]!=b->slot[i] || a->pad[i]!=b->pad[i]) return false;
    }
    return true;
}

static void Fa_Commit(PlayState* play) {
    FaLayout before, after;
    s32 i;
    Fa_Layout(&before);
    Wheel_Equip(play);
    Fa_Layout(&after);
    if (Fa_SameLayout(&before,&after)) return;
    sFaBefore = before;
    sFaAfter = after;
    for (i=0; i<24; ++i) sFaInventory[i] = gSaveContext.save.info.inventory.items[i];
    sFaAge = LINK_IS_ADULT;
    sFaUndo = true;
}

static s32 Fa_CanUndo(void) {
    FaLayout current;
    s32 i;
    if (!sFaUndo || sFaAge != LINK_IS_ADULT) return false;
    Fa_Layout(&current);
    if (!Fa_SameLayout(&current, &sFaAfter)) return false;
    for (i=0; i<24; ++i) {
        if (sFaInventory[i] != gSaveContext.save.info.inventory.items[i]) return false;
    }
    return true;
}

static void Fa_RestoreLayout(PlayState* play) {
    ItemEquips* e = &gSaveContext.save.info.equips;
    s32 i;
    if (!Fa_CanUndo()) return;
    for (i=0; i<3; ++i) {
        gAtPad[i]=sFaBefore.pad[i];
        e->buttonItems[i+1]=sFaBefore.button[i];
        e->cButtonSlots[i]=sFaBefore.slot[i];
        if (e->buttonItems[i+1]!=ITEM_NONE) Interface_LoadItemIcon1(play,i+1);
    }
    sFaUndo = false;
    SFX_PLAY_CENTERED(NA_SE_SY_DECIDE);
}
