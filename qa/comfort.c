#include <stdint.h>
#include <stdio.h>
#include <assert.h>

typedef int32_t s32;
typedef int16_t s16;
typedef uint32_t u32;
typedef uint16_t u16;
typedef uint8_t u8;
typedef struct { int beatingHeartOscillator, beatingHeartOscillatorDirection; struct { int ocarina; } restrictions; } InterfaceContext;
typedef struct { struct { int bgCheckFlags; float speed; } actor; int actionFunc, textboxBtnCooldownTimer, stateFlags1, stateFlags2, currentBoots; } Player;
typedef struct { struct { u16 button; } cur, press; struct { int stick_x, stick_y; } rel; } Input;
typedef struct { int shootingGalleryStatus, bombchuBowlingStatus, pauseCtx, transitionTrigger, transitionMode; struct { int msgMode; } msgCtx; InterfaceContext interfaceCtx; struct { Input input[1]; } state; int gameplayFrames; } PlayState;
static struct { int timerState, subTimerState, minigameState; int16_t rupeeAccumulator; struct { struct { struct { int16_t rupees; } playerData; } info; } save; } gSaveContext;
static int capacity, owned, equipped, changes, adult, cs, cutscene, testCritical, alerts, sOotfaAlertSkip;
static Player link;
static int testInstrument, used;
#define INV_CONTENT(x) testInstrument
#define Player_UseItem(p, l, id) (used = (id))
#define CUR_CAPACITY(x) capacity
#define PRINTF(...) ((void)0)
#define SFX_PLAY_CENTERED(x) ((void)0)
#define Sfx_PlaySfxCentered(x) (++alerts)
#define Health_IsCritical() testCritical
#define GET_PLAYER(p) (&link)
#define LINK_IS_ADULT adult
#define Player_InCsMode(p) cs
#define Play_InCsMode(p) cutscene
#define IS_PAUSED(p) (*(p))
#define CHECK_OWNED_EQUIP(t,b) (owned & (1 << (b)))
#define CUR_EQUIP_VALUE(t) equipped
#define BOOTS_EQUIP_TO_PLAYER(b) ((b)-1)
#define Inventory_ChangeEquipment(t,b) (equipped=(b))
#define Player_SetBootData(p,l) (++changes)
enum { TIMER_STATE_OFF=0, SUBTIMER_STATE_OFF=0, MSGMODE_NONE=0, TRANS_TRIGGER_OFF=0, TRANS_MODE_OFF=0, Player_Action_Idle=0,
       BGCHECKFLAG_GROUND=1, BTN_DLEFT=2, BTN_DRIGHT=1,
       BTN_DDOWN=8, Player_Action_8084DAB4=3, Player_Action_8084D610=4, Player_Action_8084D84C=5, ITEM_OCARINA_FAIRY=7, ITEM_OCARINA_OF_TIME=8,
       PLAYER_STATE1_23=4, PLAYER_STATE1_27=8, PLAYER_STATE1_CARRYING_ACTOR=1, PLAYER_STATE1_TALKING=2,
       PLAYER_STATE2_USING_OCARINA=1, PLAYER_STATE2_CRAWLING=2,
       EQUIP_VALUE_BOOTS_KOKIRI=1, EQUIP_VALUE_BOOTS_IRON=2, EQUIP_VALUE_BOOTS_HOVER=3 };

/* INSERT */

static void check_wallet(int start, int delta) {
    int target = start + delta, frames = 0;
    if (target > capacity) target = capacity;
    if (target < 0) target = 0;
    gSaveContext.save.info.playerData.rupees = start;
    gSaveContext.rupeeAccumulator = delta;
    while (gSaveContext.rupeeAccumulator) {
        count();
        assert(++frames < 64);
        int n = gSaveContext.save.info.playerData.rupees;
        assert(n >= 0 && n <= capacity);
    }
    assert(gSaveContext.save.info.playerData.rupees == target);
}

static void check_boots(void) {
    PlayState p = {0};
    Input i = {{BTN_DLEFT},{BTN_DLEFT}};
    link.actor.bgCheckFlags = 1;
    owned = 7; equipped = 1; adult = 1;
    int *blocked[] = {&cs, &cutscene, &p.pauseCtx, &p.msgCtx.msgMode, &p.transitionTrigger, &p.transitionMode,
                      &link.actionFunc, &link.stateFlags1, &link.stateFlags2, &link.textboxBtnCooldownTimer};
    for (unsigned j=0; j<sizeof(blocked)/sizeof(*blocked); ++j) {
        *blocked[j] = 1;
        Ootfa_QuickBoots(&link, &p, &i);
        *blocked[j] = 0;
    }
    adult = 0; Ootfa_QuickBoots(&link, &p, &i);
    adult = 1; link.actor.bgCheckFlags = 0; Ootfa_QuickBoots(&link, &p, &i);
    link.actor.bgCheckFlags = 1;
    for (owned=1; owned<8; owned+=2) {
        for (int dir=0; dir<4; ++dir) {
            for (int cur=0; cur<8; ++cur) {
                i.press.button = dir; i.cur.button = cur;
                int dest = dir==BTN_DLEFT ? 2 : 3;
                int ok = (dir==BTN_DLEFT || dir==BTN_DRIGHT) && cur==dir && (owned & (1 << (dest-1)));
                Ootfa_QuickBoots(&link, &p, &i);
                assert(changes==ok && equipped==(ok?dest:1) && link.currentBoots==equipped-1);
                Ootfa_QuickBoots(&link, &p, &i);
                assert(changes==2*ok && equipped==1 && link.currentBoots==0);
                changes = 0;
            }
        }
    }
}

static void check_shortcuts(void) {
    PlayState p = {0};
    Input i = {{BTN_DDOWN},{BTN_DDOWN}};
    for (adult = 0; adult <= 1; ++adult) {
        for (testInstrument = 0; testInstrument <= 255; ++testInstrument) {
            used = 0;
            Ootfa_QuickBoots(&link, &p, &i);
            assert(used == (testInstrument == 7 || testInstrument == 8 ? testInstrument : 0));
        }
    }
    testInstrument = 7;
    int *blocked[] = {&p.shootingGalleryStatus, &p.bombchuBowlingStatus, &p.interfaceCtx.restrictions.ocarina};
    for (int j=0; j<3; ++j) {
        *blocked[j] = 1;
        Ootfa_QuickBoots(&link, &p, &i);
        assert(!used);
        *blocked[j] = 0;
    }
    adult = 1; owned = 7; equipped = 1;
    link.actionFunc = Player_Action_8084DAB4; link.actor.bgCheckFlags = 0;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(!used);
    i.press.button = i.cur.button = BTN_DRIGHT;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(!changes);
    i.press.button = i.cur.button = BTN_DLEFT;
    gOotfaOptions &= ~FA_SHORTCUTS;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(!changes);
    gOotfaOptions = FA_DEFAULT;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(changes == 1 && equipped == 2);
    link.actionFunc = Player_Action_8084D610;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(changes == 2 && equipped == 1);
    link.actionFunc = Player_Action_8084D84C;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(changes == 3 && equipped == 2);
    link.actionFunc = Player_Action_Idle;
    link.stateFlags1 = PLAYER_STATE1_27;
    link.actor.bgCheckFlags = 1;
    i.press.button = i.cur.button = BTN_DRIGHT;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(changes == 3 && equipped == 2);
    i.press.button = i.cur.button = BTN_DLEFT;
    Ootfa_QuickBoots(&link, &p, &i);
    assert(changes == 4 && equipped == 1);
}

static void check_alarms(void) {
    PlayState p = {0};
    testCritical = 1;
    for (int i=0; i<10; ++i) {
        for (int f=0; f<20; ++f) Health_UpdateBeatingHeart(&p);
        assert(alerts==1+i/3);
    }
    testCritical = 0; Health_UpdateBeatingHeart(&p);
    testCritical = 1; p.pauseCtx = 1;
    for (int f=0; f<20; ++f) Health_UpdateBeatingHeart(&p);
    assert(alerts==4);
    p.pauseCtx = 0;
    for (int f=0; f<20; ++f) Health_UpdateBeatingHeart(&p);
    assert(alerts==5);
    gOotfaOptions = FA_ALARM_OFF;
    for (int f=0; f<100; ++f) Health_UpdateBeatingHeart(&p);
    assert(alerts==5);
    gOotfaOptions = FA_ALARM_NORMAL;
    for (int f=0; f<100; ++f) Health_UpdateBeatingHeart(&p);
    assert(alerts==10);
    u8 header[16] = {0};
    assert(Ootfa_LoadOptions(header)==FA_DEFAULT);
    for (unsigned flags=0; flags<0x4000; ++flags) {
        if ((flags & FA_ALARM_MASK)==FA_ALARM_MASK) continue;
        gOotfaOptions=flags;
        Ootfa_SaveOptions(header);
        assert(Ootfa_LoadOptions(header)==flags);
        for (int j=0; j<12; ++j) assert(header[j]==0);
        header[13]^=1;
        assert(Ootfa_LoadOptions(header)==FA_DEFAULT);
    }
}

static void check_view(void) {
    u8 header[16] = {0};
    for (int x=0; x<=127; ++x) {
        int scaled = Ootfa_LookAxis(x);
        assert(scaled == -Ootfa_LookAxis(-x) && scaled <= x);
        if (x) assert(scaled >= Ootfa_LookAxis(x-1) && scaled > 0);
        if (x>=64) assert(scaled == x);
    }
    for (int mode=0; mode<32; ++mode) {
        gOotfaView = mode;
        gOotfaOptions = FA_FAST_TEXT;
        Ootfa_SaveOptions(header);
        gOotfaView = 0;
        assert(Ootfa_LoadOptions(header)==FA_FAST_TEXT && gOotfaView==mode);
        for (int k=12; k<16; k++) {
            for (int bit=1; bit<256; bit*=2) {
                header[k] ^= bit;
                assert(Ootfa_LoadOptions(header)==FA_DEFAULT && gOotfaView==FA_VIEW_DEFAULT);
                header[k] ^= bit;
            }
        }
    }
    header[12] = 0xD6;
    header[15] = 0xA9 ^ header[13] ^ header[14];
    assert(Ootfa_LoadOptions(header)==FA_FAST_TEXT && gOotfaView==FA_VIEW_DEFAULT);
}

static void check_tuning(void) {
    PlayState p = {0};
    Player player = {0};
    for (int precise=0; precise<2; ++precise) {
        gOotfaView = precise ? FA_AIM : 0;
        for (int speed=0; speed<3; ++speed) {
            gOotfaTune[FA_LOOK_X] = speed;
            for (int zone=0; zone<3; ++zone) {
                gOotfaTune[FA_DEADZONE] = zone;
                int prev = 0;
                for (int x=0; x<=127; ++x) {
                    int r = Ootfa_TuneAxis(x, FA_LOOK_X);
                    assert(r >= prev && r <= (x > 64 ? x : 64));
                    assert(!r == (x <= zone * 4));
                    assert(-r == Ootfa_TuneAxis(-x, FA_LOOK_X));
                    if (!zone && !speed) assert(r == (precise ? Ootfa_LookAxis(x) : x));
                    int y = Ootfa_TuneAxis(x, FA_LOOK_Y);
                    gOotfaTune[FA_MIRROR] = 1;
                    assert(-r == Ootfa_TuneAxis(x, FA_LOOK_X) && y == Ootfa_TuneAxis(x, FA_LOOK_Y));
                    gOotfaTune[FA_MIRROR] = 0;
                    prev = r;
                }
            }
        }
    }
    for (int a=0; a<=255; ++a) {
        assert(Ootfa_DimAlpha(a, 0) == a);
        assert(Ootfa_DimAlpha(a, 2) <= Ootfa_DimAlpha(a, 1) && Ootfa_DimAlpha(a, 1) <= a);
    }
    p.gameplayFrames = 100;
    cutscene = testCritical = 0;
    gOotfaTune[FA_BUTTON_DIM] = 3;
    for (int i=1; i<=80; ++i) assert(Ootfa_ItemDim(&p, &player) == (i < 48 ? 0 : (i < 60 ? 1 : 2)));
    p.state.input[0].rel.stick_x = 20;
    assert(!Ootfa_ItemDim(&p, &player));
    gOotfaTune[FA_BUTTON_DIM] = 2;
    assert(Ootfa_ItemDim(&p, &player) == 2);
    testCritical = 1;
    assert(!Ootfa_ItemDim(&p, &player));
    testCritical = 0;
    gSaveContext.timerState = 4;
    assert(!Ootfa_ItemDim(&p, &player));
    gSaveContext.timerState = 0;
    player.stateFlags1 = PLAYER_STATE1_23;
    assert(!Ootfa_ItemDim(&p, &player));
    Ootfa_RestoreOptions();
}

int main(void) {
    int limits[] = {99,200,500};
    for (int c=0; c<3; ++c) {
        capacity = limits[c];
        for (int n=0; n<=capacity; ++n)
            for (int delta=-510; delta<=510; ++delta) check_wallet(n,delta);
    }
    check_boots();
    check_shortcuts();
    check_alarms();
    check_view();
    check_tuning();
    puts("Wallet limits, conditional boots, alert cadence and reset OK");
}
