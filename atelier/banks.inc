// File-select overlay only. Each group has one directory per selectable profile.
// The resident display-list references and linked player overlays change together.
#include "dma.h"
typedef struct {
    u32 magic, count, words, checksum;
    u32 records[1020];
} AtDirectory;
static AtDirectory sAtDirectory ALIGNED(16);

static s32 Atelier_Switch(s32 profile, s32 restore) {
    AtDirectory* dir = &sAtDirectory;
    u32 i, check = 0, addr;
    u32* p;
    if (DmaMgr_DmaRomToRam(0x2200000 + profile * 4096, dir, sizeof(*dir)) != 0 ||
        dir->magic != (0x41543100 | profile) || dir->count > 32 || dir->words > 192) return 0;
    for (i=0; i<1020; i++) check = check*33 + dir->records[i];
    if (check != dir->checksum) return 0;
    p = dir->records;
    for (i=0; i<dir->count; i++, p+=3) {
        if (p[0] >= 1510 || p[0] < 34 || (p[1]&15) || (p[2]&15) ||
            p[1] < 0x100000 || p[1] >= p[2] || p[2] > 0x2800000) return 0;
    }
    for (i=0; i<dir->words; i++, p+=3) {
        addr = p[0];
        if (addr < 0x80070000 || addr >= 0x80120000 || (addr&3) ||
            (*(u32*)addr != p[1] && *(u32*)addr != p[2])) return 0;
    }
    p = dir->records;
    for (i=0; i<dir->count; i++, p+=3) {
        gDmaDataTable[p[0]].romStart = p[1];
        gDmaDataTable[p[0]].romEnd = p[2];
    }
    for (i=0; i<dir->words; i++, p+=3) {
        if (restore) p[2] = p[1];
        if (*(u32*)p[0] != p[2]) {
            *(u32*)p[0] = p[2];
            osWritebackDCache((void*)p[0], 4);
            osInvalICache((void*)p[0], 4);
        }
    }
    return 1;
}

static void Atelier_Apply(void) {
    s32 i;
    // Back out the previous profile before applying a different one.

    u8 next[3];
    next[0] = gAt[AT_MODEL];
    next[1] = 5 + gAt[AT_CAST];
    next[2] = 7 + gAt[AT_FOREST];
    gAtError = 0;
    if (gAtPrevious && !Atelier_Switch(gAtPrevious, 1)) {
        gAtError = 1;
        return;
    }
    for (i=0; i<3; i++) {
        if (!Atelier_Switch(next[i], 0)) {
            gAtError = 1;
            return;
        }
    }
    gAtPrevious = next[0];
    gOotfaOutfit = gAt[AT_TUNIC];
    gFaAssist[FA_TRAIL] = gAt[AT_TRAIL];
    gFaAssist[FA_TAP] = gAt[AT_WHEEL];
    gAtMuted = gAtJump = gAtSprint = 0;
    for (i=0; i<3; i++) gAtPad[i] = 0;
}
