/* US 1.2 uses bytes 0..11 of the 16-byte header. All save slots and their
 * checksums live outside the header. Only an explicit B in Options writes it. */
u16 gOotfaOptions = FA_DEFAULT;
u8 gOotfaView = FA_VIEW_DEFAULT;

static u16 Ootfa_LoadOptions(const u8* header) {
    u16 flags = (header[13] << 8) | header[14];
    u8 check = 0xA9 ^ header[13] ^ header[14];
    gOotfaView = FA_VIEW_DEFAULT;
    if ((flags & 0xC000) || (flags & FA_ALARM_MASK) == FA_ALARM_MASK) return FA_DEFAULT;
    // Support the four-page build and reject incomplete or unrelated headers.
    if (header[12] == 0xD6 && header[15] == check) return flags;
    if ((header[12] & 0xE0) != 0x60 || header[15] != (check ^ header[12])) return FA_DEFAULT;
    gOotfaView = header[12] & 0x1F;
    return flags;
}

void Ootfa_SaveOptions(u8* header) {
    header[12] = 0x60 | (gOotfaView & 0x1F);
    header[13] = gOotfaOptions >> 8;
    header[14] = gOotfaOptions & 0xFF;
    header[15] = 0xA9 ^ header[12] ^ header[13] ^ header[14];
}

u16 gOotfaCheats;
u8 gOotfaOutfit;
u8 gOotfaBoxOpen;

// Pause overrides last through scene/overlay reloads, never through file select.
static u16 sFaOriginalOptions;
static u8 sFaOriginalView;
static u8 sFaTemporary;
u8 gOotfaTune[FA_TUNE_COUNT];

u16 Ootfa_DimAlpha(u16 alpha, s32 mode) {
    if (mode == 1) return (alpha * 3 + 2) >> 2;
    if (mode == 2) return (alpha + 1) >> 1;
    return alpha;
}

void Ootfa_KeepOptions(void) {
    if (!sFaTemporary) {
        sFaOriginalOptions = gOotfaOptions;
        sFaOriginalView = gOotfaView;
        sFaTemporary = 1;
    }
}

void Ootfa_RestoreOptions(void) {
    s32 i;
    for (i = 0; i < FA_TUNE_COUNT; i++) gOotfaTune[i] = 0;
    if (sFaTemporary) {
        gOotfaOptions = sFaOriginalOptions;
        gOotfaView = sFaOriginalView;
        sFaTemporary = 0;
    }
}
