"""Test the compiled-in changes using minimal host shims, without a ROM or save."""
from pathlib import Path
import subprocess
import sys
import tempfile

tree = Path(sys.argv[1]) / 'src'
player = (tree / 'overlays/actors/ovl_player_actor/z_player.c').read_text()
health = (tree / 'code/z_lifemeter.c').read_text()
hud = (tree / 'code/z_parameter.c').read_text()
wallet = hud[hud.index('if (gSaveContext.rupeeAccumulator != 0)'):hud.index('switch (interfaceCtx->unk_1EC)')]
boots = player[player.index('static void Ootfa_QuickBoots'):player.index('void Player_Update(Actor* thisx, PlayState* play) {')]
look = player[player.index('static s16 Ootfa_LookAxis'):player.index('s16 func_8084ABD8(PlayState* play, Player* this, s32 arg2, s16 arg3) {')]
dim = hud[hud.index('static s32 Ootfa_ItemDim'):hud.index('void Interface_Draw(PlayState* play)')]
dim = dim.split('extern u32 gOotfaSecretTick;')[0]  # Field HUD assets are outside the function under test.
heart = health[health.index('void Health_UpdateBeatingHeart('):health.index('u32 Health_IsCritical(')]
prefs = (tree.parent/'include/ootfa_settings.h').read_text().replace('#include "ultra64.h"', '')
code = Path(__file__).with_suffix('.c').read_text().replace('/* INSERT */', '\n'.join((
    prefs, (tree/'code/ootfa_preferences.inc').read_text(), 'static void count(void) {', wallet, '}', boots, look, dim, heart)))
with tempfile.TemporaryDirectory() as d:
    exe = Path(d) / 'comfort'
    subprocess.run(['cc', '-xc', '-std=c99', '-O2', '-fsanitize=undefined,bounds', '-fno-sanitize-recover=all',
                    '-', '-o',exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True)
