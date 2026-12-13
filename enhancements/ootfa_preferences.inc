/* US 1.2 uses bytes 0..11 of the 16-byte header. All save slots and their
 * checksums live outside the header. Only an explicit B in Options writes it. */
u16 gOotfaOptions = FA_DEFAULT;

static u16 Ootfa_LoadOptions(const u8* header) {
    u16 flags = (header[13] << 8) | header[14];
    if (header[12] != 0xD6 || header[15] != (0xA9 ^ header[13] ^ header[14]) ||
        (flags & 0xC000) || (flags & FA_ALARM_MASK) == FA_ALARM_MASK) {
        return FA_DEFAULT;
    }
    return flags;
}

void Ootfa_SaveOptions(u8* header) {
    header[12] = 0xD6;
    header[13] = gOotfaOptions >> 8;
    header[14] = gOotfaOptions & 0xFF;
    header[15] = 0xA9 ^ header[13] ^ header[14];
}

u16 gOotfaCheats;
u8 gOotfaOutfit;
u8 gOotfaBoxOpen;
