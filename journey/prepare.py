"""Install the Journey UI and optional play changes on a prepared Hub tree."""
from pathlib import Path
import shutil
import sys
from plus_assets import font_path
from . import menu, labels, runtime

ROOT=Path(__file__).parent
FS='src/overlays/gamestates/ovl_file_choose/'
SCOPE='src/overlays/misc/ovl_kaleido_scope/'
SHOP='src/overlays/actors/ovl_En_Ossan/'
CODE='src/code/'
FILES={
    FS+'z_file_choose.c':runtime.choose,
    FS+'ootfa_hub_options.inc':menu.options,
    FS+'ootfa_hub_draw.inc':menu.draw,
    SCOPE+'ootfa_cheatbox.inc':runtime.pause,
    SCOPE+'z_kaleido_map.c':runtime.world,
    SHOP+'z_en_ossan.c':runtime.shop,
    'src/overlays/actors/ovl_player_actor/z_player.c':runtime.player,
    CODE+'z_play.c':runtime.play,
    CODE+'z_actor.c':runtime.actor,
    CODE+'z_camera.c':runtime.camera,
    CODE+'z_kankyo.c':runtime.weather,
    CODE+'z_parameter.c':runtime.hud,
    CODE+'z_message.c':runtime.messages,
    CODE+'ootfa_read.inc':runtime.reading,
    CODE+'ootfa_v9_runtime.inc':runtime.glyphs,
    CODE+'ootfa_wheel.inc':runtime.wheel,
}
def stage(tree,ref,restore=False):
    base=tree/'.journey-base'
    if restore:
        for rel in FILES:
            shutil.copyfile(base/rel,tree/rel)
        shutil.rmtree(base)
        return
    if base.exists(): raise ValueError('Journey already installed')
    edits={rel:'#include "nx_state.h"\n'+fn((tree/rel).read_text()) for rel,fn in FILES.items()}
    font=font_path(ref)
    labels.extras(tree/FS,font)
    labels.other(tree,font,FS,SCOPE,SHOP)
    for folder,name in [('include','state.h'),('include','progress.h'),(FS,'report.inc'),(SHOP,'shop.inc'),
                        (CODE,'history.inc'),(CODE,'hud.inc')]:
        shutil.copyfile(ROOT/name,tree/folder/('nx_'+name))
    for rel,data in edits.items():
        dest=base/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(tree/rel,dest)
        (tree/rel).write_text(data)

if __name__=='__main__':
    stage(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1]=='restore')
