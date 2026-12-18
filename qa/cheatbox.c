#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef int32_t s32;
typedef int16_t s16;
typedef int8_t s8;
typedef uint16_t u16;
typedef uint8_t u8;
typedef struct { int state, debugState, mainState; } PauseContext;
typedef struct { struct { int stick_y; } rel; struct { u16 button; } press; } Input;
typedef struct {} PlayState;
static struct {
    int rupeeAccumulator;
    struct { struct { struct { s16 health, healthCapacity, isDoubleDefenseAcquired; } playerData; } info; } save;
} gSaveContext;

enum { PAUSE_STATE_MAIN=6, PAUSE_DEBUG_STATE_CLOSED=0, PAUSE_MAIN_STATE_IDLE=0,
       PAUSE_MAIN_STATE_IDLE_CURSOR_ON_SONG=1, BTN_L=1, BTN_R=2, BTN_A=4, BTN_B=8,
       BTN_START=16, BTN_DUP=32, BTN_DDOWN=64, BTN_DLEFT=128, BTN_DRIGHT=256, BTN_Z=512 };
enum { ITEM_DEKU_STICK, ITEM_DEKU_NUT, ITEM_BOW, ITEM_BOMBCHU, ITEM_SLINGSHOT,
       ITEM_DEKU_SEEDS, ITEM_BOMB, ITEM_MAGIC_BEAN, COUNT };
static int ammo[COUNT];
#define AMMO(i) ammo[i]
#define CUR_CAPACITY(i) 40
#define SFX_PLAY_CENTERED(...) ((void)0)
#define PRINTF(...) ((void)0)
#define UNUSED
#define UNUSED_NDEBUG

static int paletteChanges;
void Ootfa_UpdateHUDPalette(void) { paletteChanges++; }

/* INSERT */

static PauseContext pauseCtx;
static int press(int button) {
    Input input = {{0},{button}};
    return Ootfa_CheatInput(&pauseCtx, &input);
}

static void check_custom_defaults(void) {
    u16 original = FA_INVERT | FA_ALARM_OFF | FA_REPEAT;
    u8 view = FA_WIDE | FA_AIM;
    gOotfaOptions = original;
    gOotfaView = view;
    assert(press(BTN_L) && press(BTN_Z) && press(BTN_A));
    assert(gOotfaView == FA_AIM);
    assert(press(BTN_DUP) && press(BTN_DUP) && sFaChoice == 7);
    assert(press(BTN_DRIGHT) && !(gOotfaOptions & FA_ALARM_MASK));
    assert(press(BTN_DLEFT) && gOotfaOptions == original);
    assert(press(BTN_DLEFT) && (gOotfaOptions & FA_ALARM_MASK) == FA_ALARM_NORMAL);
    assert(press(BTN_Z) && press(BTN_A) && (gOotfaOptions & FA_SHORTCUTS));
    // Resetting cheats cannot discard either settings page.
    assert(press(BTN_Z) && press(BTN_Z) && press(BTN_A) && press(BTN_R));
    assert(!gOotfaCheats && gOotfaView == FA_AIM && (gOotfaOptions & FA_SHORTCUTS));
    assert(press(BTN_Z) && press(BTN_Z) && press(BTN_R));
    assert(gOotfaView == view && gOotfaOptions == original);
    assert(press(BTN_START) && !gOotfaBoxOpen);
}

int main(void) {
    u8 before[16] = {0}, after[16] = {0};
    Ootfa_SaveOptions(before);
    assert(!press(BTN_L) && !gOotfaBoxOpen);
    pauseCtx.state = PAUSE_STATE_MAIN;
    assert(!press(BTN_A) && !gOotfaBoxOpen);
    assert(press(BTN_L) && gOotfaBoxOpen);
    for (int i=0; i<8; ++i) {
        assert(press(BTN_A) && gOotfaCheats == (1 << (i+1))-1);
        assert(press(BTN_DDOWN));
    }
    for (int i=1; i<=7; ++i) assert(press(BTN_A) && gOotfaOutfit==i%7);
    assert(press(BTN_DLEFT) && gOotfaOutfit==6);
    assert(press(BTN_Z) && sFaQuickTab==1 && !sFaChoice);
    for (int page=1; page<=2; ++page) {
        for (int i=0; i<9; ++i) {
            int k=9*(page-1)+i;
            int value=Ootfa_QuickValue(k);
            assert(press(BTN_A) && value!=Ootfa_QuickValue(k));
            assert(press(BTN_DLEFT) && value==Ootfa_QuickValue(k));
            assert(press(BTN_DDOWN));
        }
        assert(press(BTN_A));
        assert(press(BTN_Z));
    }
    assert(sFaQuickTab == 3 && Ootfa_PanelRows() == 6);
    assert(press(BTN_DUP) && sFaChoice == 5 && press(BTN_DDOWN) && !sFaChoice);
    for (int i=0; i<FA_TUNE_COUNT; ++i) {
        assert(press(BTN_DLEFT) && gOotfaTune[i] == sFaTuneCounts[i]-1);
        assert(sFaTuneValues[i][gOotfaTune[i]] < 19);
        assert(press(BTN_A) && !gOotfaTune[i] && press(BTN_A) && gOotfaTune[i]==1);
        assert(press(BTN_DDOWN));
    }
    assert(press(BTN_Z));
    assert(!sFaQuickTab && gOotfaOptions==(FA_DEFAULT ^ FA_SHORTCUTS) &&
           gOotfaView==(FA_VIEW_DEFAULT ^ FA_WIDE));
    assert(press(BTN_Z) && press(BTN_R));
    for (int i=0; i<FA_TUNE_COUNT; ++i) assert(!gOotfaTune[i]);
    assert(gOotfaOptions==FA_DEFAULT && gOotfaView==FA_VIEW_DEFAULT && paletteChanges==3);
    assert(gOotfaCheats==255 && gOotfaOutfit==6);
    assert(press(BTN_A) && press(BTN_B) && !gOotfaBoxOpen);
    assert(gOotfaView==(FA_VIEW_DEFAULT ^ FA_WIDE));
    Ootfa_RestoreOptions();
    assert(gOotfaView==FA_VIEW_DEFAULT);
    Ootfa_SaveOptions(after);
    assert(!memcmp(before,after,16) && gOotfaCheats==255);
    gSaveContext.save.info.playerData.healthCapacity = 48;
    assert(Health_ChangeBy(NULL,48));
    assert(Health_ChangeBy(NULL,-48) && gSaveContext.save.info.playerData.health==48);
    Rupees_ChangeBy(10);
    Rupees_ChangeBy(-5);
    assert(gSaveContext.rupeeAccumulator==10);
    Inventory_ChangeAmmo(ITEM_DEKU_NUT, 6);
    Inventory_ChangeAmmo(ITEM_DEKU_NUT, -2);
    assert(ammo[ITEM_DEKU_NUT]==6);
    assert(press(BTN_L) && press(BTN_R));
    assert(!gOotfaCheats && !gOotfaOutfit && press(BTN_START) && !gOotfaBoxOpen);
    Rupees_ChangeBy(-5);
    Inventory_ChangeAmmo(ITEM_DEKU_NUT, -2);
    assert(gSaveContext.rupeeAccumulator==5 && ammo[ITEM_DEKU_NUT]==4);
    assert(Health_ChangeBy(NULL,-4) && gSaveContext.save.info.playerData.health==44);
    gOotfaOptions |= FA_HARD;
    assert(Health_ChangeBy(NULL,-4) && gSaveContext.save.info.playerData.health==36);
    assert(!Health_ChangeBy(NULL,-32768) && !gSaveContext.save.info.playerData.health);
    check_custom_defaults();
    puts("Pause gates, 24 temporary preferences, eight flags, six colors, reset, header, health, wallet, ammo and damage OK");
}
