"""Exercise the US 1.2 camera, collision, idle and spell guards without ROMs."""
from pathlib import Path
import subprocess
import sys
import tempfile

tree = Path(sys.argv[1]) / 'src'
camera = (tree/'code/z_camera.c').read_text()
horse = (tree/'overlays/actors/ovl_En_Horse/z_en_horse.c').read_text()
player = (tree/'overlays/actors/ovl_player_actor/z_player.c').read_text()

def between(source, start, end):
    first = source.index(start)
    return source[first:source.index(end,first)]

code = r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
typedef int16_t s16;
typedef int s32;
typedef int Collider;
#define ABS(x) abs(x)
struct Pos { struct { s16 y; } rot; };
static int door(s16 yaw, s16 ref) {
    struct Pos player = {{yaw}}, *playerPosRot = &player, referencePosRot = {{ref}};
    struct { s16 targetYaw; } result, *rwData = &result;
''' + between(camera,'rwData->targetYaw = ABS((s16)(playerPosRot->rot.y - referencePosRot.rot.y))','FALLTHROUGH;') + r'''
    return result.targetYaw;
}
''' + between(horse,'static s32 Ootfa_HorseRegistered','void EnHorse_PostDraw(') + r'''
typedef struct {
    int currentShield, rightHandType, weapon, twoHands;
    struct { int actionVar1; } av1;
} Player;
typedef int PlayState;
static int requested, cancelled, started;
#define Magic_RequestChange(...) requested
#define func_8008EC70(p) (++cancelled)
#define Player_SetupActionPreserveItemAction(...) (++started)
''' + between(player,'void func_8083AF44(PlayState* play, Player* this, s32 magicSpell) {',
              '    LinkAnimation_PlayOnceSetSpeed(') + r'''
}
#define Player_HoldsTwoHandedWeapon(p) ((p)->twoHands)
#define Player_GetMeleeWeaponHeld2(p) ((p)->weapon)
enum { FIDGET_SWORD_SWING=5, FIDGET_ADJUST_SHIELD, FIDGET_SWORD_SWING_TWO_HAND=12,
       PLAYER_MODELTYPE_RH_SHIELD=1, PLAYER_SHIELD_NONE=0 };
static int idle(Player* this, int commonType) {
    int fidgetType = -1;
''' + between(player,'if (((commonType + FIDGET_SWORD_SWING != FIDGET_SWORD_SWING)',
              '                }\n            }\n') + r'''
    return fidgetType;
}
typedef struct { float x,y,z; } Point;
typedef struct { struct { struct { Point pos; } world; } actor; Point riderPos; } Mount;
static void check_spawn(Point world) {
    Mount horse = {0}, rider = {0};
    Mount *rideActor = &horse, *this = &horse;
    horse.actor.world.pos = world;
    horse.riderPos = world;
''' + between(horse,'    this->riderPos.x = 0.0f;', '    this->noInputTimer = 0;') + r'''
    this = &rider;
''' + between(player,'    this->actor.world.pos.x = rideActor->actor.world.pos.x + rideActor->riderPos.x;', '    this->yaw =') + r'''
    assert(rider.actor.world.pos.x == world.x && rider.actor.world.pos.z == world.z);
    assert(rider.actor.world.pos.y == world.y + 43.0f);
}
int main(void) {
    check_spawn((Point){1220,0,100});
    check_spawn((Point){-1400,0,100});
    check_spawn((Point){100,0,1200});
    check_spawn((Point){-2300,173,-2550});
    Collider parts[6] = {0};
    Collider *list[6] = {0};
    for (int i=0; i<6; i++) {
        assert(!Ootfa_HorseRegistered(list,i,parts+i));
        list[i] = parts+i;
        for (int j=0; j<=i; j++) assert(Ootfa_HorseRegistered(list,i+1,parts+j));
    }
    assert(!Ootfa_HorseRegistered(list,0,parts));
    for (int ref=-32768; ref<32768; ref+=8191) {
        for (int yaw=-32768; yaw<32768; yaw++) {
            int diff = abs(yaw-ref);
            if (diff>32768) diff=65536-diff;
            assert(door(yaw,ref)==(s16)(diff>=16384 ? ref-32767 : ref));
        }
    }
    Player p = {0};
    func_8083AF44(NULL,&p,5);
    assert(cancelled==1 && started==0 && p.av1.actionVar1==0);
    requested=1;
    func_8083AF44(NULL,&p,5);
    assert(cancelled==1 && started==1 && p.av1.actionVar1==2);
    assert(idle(&p,0)==-1 && idle(&p,1)==-1);
    p.rightHandType=1;
    assert(idle(&p,1)==-1);
    p.currentShield=1;
    assert(idle(&p,1)==FIDGET_ADJUST_SHIELD);
    p.weapon=1;
    assert(idle(&p,0)==FIDGET_SWORD_SWING);
    p.rightHandType=0;
    p.twoHands=1;
    assert(idle(&p,0)==FIDGET_SWORD_SWING_TWO_HAND && idle(&p,1)==-1);
    puts("Saddle offset, wrapped door angles, collision-list reuse, item poses and spell preview guards OK");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'guards'
    subprocess.run(['cc','-xc','-std=c99','-O2','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                    '-', '-o',exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True)
