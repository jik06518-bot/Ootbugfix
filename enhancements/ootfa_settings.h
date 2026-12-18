#ifndef OOTFA_SETTINGS_H
#define OOTFA_SETTINGS_H
#include "ultra64.h"

#define FA_FAST_TEXT    (1 << 0)
#define FA_ALARM_NORMAL (1 << 1)
#define FA_ALARM_OFF    (1 << 2)
#define FA_ALARM_MASK   (FA_ALARM_NORMAL | FA_ALARM_OFF)
#define FA_CONTRAST     (1 << 3)
#define FA_SHORTCUTS    (1 << 4)
#define FA_REPEAT       (1 << 5)
#define FA_PICKUP       (1 << 6)
#define FA_SHOP         (1 << 7)
#define FA_INVERT       (1 << 8)
#define FA_CLIMB        (1 << 9)
#define FA_PUSH         (1 << 10)
#define FA_SWIM         (1 << 11)
#define FA_HOOD         (1 << 12)
#define FA_HARD         (1 << 13)
#define FA_DEFAULT (FA_CONTRAST | FA_SHORTCUTS | FA_REPEAT | FA_PICKUP | FA_SHOP | FA_CLIMB | FA_PUSH)
extern u16 gOotfaOptions;
#define FA_ENABLED(flag) ((gOotfaOptions & (flag)) != 0)

// Separate byte for the five settings on the View tab.
#define FA_WIDE   (1 << 0)
#define FA_STEADY (1 << 1)
#define FA_AIM    (1 << 2)
#define FA_CENTER (1 << 3)
#define FA_INK    (1 << 4)
#define FA_VIEW_DEFAULT (FA_CENTER | FA_INK)
extern u8 gOotfaView;
#define FA_VIEW(flag) ((gOotfaView & (flag)) != 0)

// Temporary modifiers, outside both the SRAM header and save slots.
extern u16 gOotfaCheats;
extern u8 gOotfaOutfit;
extern u8 gOotfaBoxOpen;
#define FA_LIFE    (1 << 0)
#define FA_MAGIC   (1 << 1)
#define FA_AIR     (1 << 2)
#define FA_COOL    (1 << 3)
#define FA_CARROTS (1 << 4)
#define FA_MONEY   (1 << 5)
#define FA_SUPPLY  (1 << 6)
#define FA_RUN     (1 << 7)
#define FA_CHEAT(flag) ((gOotfaCheats & (flag)) != 0)

// Six pause-only controls, never written to SRAM. Zero keeps vanilla behaviour.
enum { FA_LOOK_X, FA_LOOK_Y, FA_MIRROR, FA_DEADZONE, FA_BUTTON_DIM, FA_MAP_DIM, FA_TUNE_COUNT };
extern u8 gOotfaTune[FA_TUNE_COUNT];
u16 Ootfa_DimAlpha(u16 alpha, s32 mode);
void Ootfa_UpdateHUDPalette(void);
void Ootfa_KeepOptions(void);
void Ootfa_RestoreOptions(void);
void Ootfa_SaveOptions(u8* header);
#endif
