    // Values 4..7 record the exact bottle slot at button press, even if the player
    // reassigns that shortcut while the item is held. Never index C arrays with them.
    if (button >= 4) {
        s32 slot = SLOT_BOTTLE_1 + button-4;
        s32 i;
        if (slot > SLOT_BOTTLE_4) return;
        if (gSaveContext.save.info.inventory.items[slot] == ITEM_BOTTLE_MILK_FULL && item == ITEM_BOTTLE_EMPTY)
            item = ITEM_BOTTLE_MILK_HALF;
        gSaveContext.save.info.inventory.items[slot] = item;
        for (i=1; i<=3; i++) {
            if (gSaveContext.save.info.equips.cButtonSlots[i-1] == slot) {
                gSaveContext.save.info.equips.buttonItems[i] = item;
                Interface_LoadItemIcon1(play,i);
                gSaveContext.buttonStatus[i] = BTN_ENABLED;
            }
        }
        play->pauseCtx.cursorItem[PAUSE_ITEM] = item;
        return;
    }
