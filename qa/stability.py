"""Run EnDodongo's actual actor-selection loop with a synthetic actor list."""
from pathlib import Path
import subprocess
import sys
import tempfile

tree = Path(sys.argv[1])
source = (tree / 'src/overlays/actors/ovl_En_Dodongo/z_en_dodongo.c').read_text()
start = source.index('s32 EnDodongo_AteBomb(EnDodongo* this, PlayState* play) {')
code = source[start:source.index('\n}', start) + 2]
fixture = """
#include <assert.h>
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
typedef int s32;
typedef float f32;
enum {ACTORCAT_EXPLOSIVE, ACTOR_EN_BOM, ACTOR_EN_BOMBF, ACTOR_EN_BOM_CHU};
typedef struct {float x, y, z;} Vec;
typedef struct Actor {
    int params, id;
    void* update;
    struct Actor *parent, *child, *next;
    struct {Vec pos;} world;
} Actor;
typedef struct {Actor actor; Vec mouthPos;} EnDodongo;
typedef struct {struct {struct {Actor* head;} actorLists[1];} actorCtx;} PlayState;
""" + code + """
int main(void) {
    PlayState play = {0};
    for (int id=ACTOR_EN_BOM; id<ACTOR_EN_BOM_CHU+2; ++id) {
        EnDodongo d = {0};
        Actor candidate = {.id=id, .update=&play};
        Actor skipped = {.id=ACTOR_EN_BOM_CHU, .update=&play, .next=&candidate};
        play.actorCtx.actorLists[0].head=&skipped;
        assert(EnDodongo_AteBomb(&d,&play) == (id==ACTOR_EN_BOM || id==ACTOR_EN_BOMBF));
        assert(!skipped.parent);
        assert(d.actor.child==(id==ACTOR_EN_BOM ? &candidate : NULL));
        assert(d.actor.parent==(id==ACTOR_EN_BOMBF ? &candidate : NULL));
        assert(!EnDodongo_AteBomb(&d,&play));
        candidate.parent=NULL;
        candidate.update=NULL;
        assert(!EnDodongo_AteBomb(&d,&play));
    }
    puts("Dodongo skips incompatible, attached and deleted actors; both supported types work");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'test'
    subprocess.run(['cc','-xc','-std=c99','-fsanitize=undefined','-fno-sanitize-recover=all',
                    '-', '-o',exe],input=fixture,text=True,check=True)
    subprocess.run([exe],check=True)
