// The allow-list is expressed in 8-byte display-list commands. Only modify the
// primitive color used by the blade, never vertices, collision or animation.
#include "object.h"
#include "ootfa_blades.inc"

static void Fa_Blade(PlayState* play) {
    static const u32 colors[] = {0, 0x54C9FFFF, 0xFF742EFF, 0x59FF88FF};
    static u8 touched;
    Player* player = GET_PLAYER(play);
    ObjectEntry* obj;
    const u16* list;
    s32 slot, i;
    u32 original, value;
    u32* command;
    if ((!gFaBlade && !touched) || gFaBlade > 3 || gAtPrevious > 4 || !player) return;
    slot = player->actor.objectSlot;
    if (slot < 0 || slot >= play->objectCtx.numEntries) return;
    obj = &play->objectCtx.slots[slot];
    if (obj->id != (LINK_IS_ADULT ? OBJECT_LINK_BOY : OBJECT_LINK_CHILD) || !obj->segment) return;
    list = sFaBladeOffsets[gAtPrevious][!LINK_IS_ADULT];
    for (i=0; list[i]; ++i) {
        command = (u32*)obj->segment + 2*list[i];
        original = (gAtPrevious == 4 && LINK_IS_ADULT && i==0) ? 0xBFE7FFFF : 0xFFFFFFFF;
        if (command[0]!=0xFA000000 || (command[1]!=original &&
            command[1]!=colors[1] && command[1]!=colors[2] && command[1]!=colors[3])) continue;
        value = gFaBlade ? colors[gFaBlade] : original;
        if (command[1]!=value) {
            command[1] = value;
            osWritebackDCache(command,8);
        }
    }
    touched = gFaBlade;
}
