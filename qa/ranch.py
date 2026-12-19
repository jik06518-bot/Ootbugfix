"""Boot a private adult pre-rental SRAM copy with controller input and read-only observation."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

from qa.save_slots import slot, checksum
from remaster.smoke import prepare, swap

QA = Path(__file__).resolve().parent


def pre_rental(raw):
    # prepare checks the original SRAM header and both checksums before staging
    # a daytime adult save at the Temple of Time with normal sword and shield.
    buf = swap(prepare(raw, child=False))
    for n in (0, 3):
        data = slot(buf, n)
        if int.from_bytes(data[0xed6:0xed8], 'big') & 0x100:
            raise ValueError('Use a first slot from before obtaining Epona')
        struct.pack_into('>I', data, 0x10, 0)  # daytime
        struct.pack_into('>H', data, 0x34, 99)
        data[0x74+7] = 8  # Ocarina of Time
        data[0x69] = 8
        data[0x6c] = 7  # C-left
        quest = int.from_bytes(data[0xa4:0xa8], 'big')
        struct.pack_into('>I', data, 0xa4, quest | (1 << 13))
        struct.pack_into('>H', data, len(data)-2, checksum(data))
    return swap(buf)


def observe(source, linker):
    # No scene/placement configuration and no ride setup. Sample only live fields.
    marker = '    if (scene_fixture_enabled && !scene_fixture_done && frame >= fixture_first'
    if source.count(marker) != 1:
        raise ValueError('Use the pinned observer revision')
    addr = re.search(r'0x([0-9a-f]+) +gOotfaCheats\b',linker)
    if not addr:
        raise ValueError('Missing Plus symbols')
    sample = r'''
    if ((frame % 30) == 0 && current.player && fixture_save_context) {
        uint32_t s = fixture_save_context;
        fprintf(trace_file,"{\"kind\":\"ranch\",\"frame\":%u,\"scene\":%u,\"age\":%u,"
                "\"night\":%u,\"rupees\":%u,\"song\":%u,\"ocarina\":%u,\"owned\":%u,"
                "\"race\":%u,\"cheats\":%u}\n",
                frame, current.scene, debug_read32(s+4),debug_read32(s+0x10),
                debug_read16(s+0x34),(debug_read32(s+0xa4)>>13)&1,debug_read8(s+0x7b),
                (debug_read16(s+0xed6)>>8)&1, debug_read16(s+0x13fa)&15,debug_read16(CHEAT_ADDR));
    }
'''
    return source.replace(marker, sample.replace('CHEAT_ADDR','0x'+addr[1]+'U')+marker)


def validate(events):
    cfg = [e for e in events if e['kind']=='external_fixture_config']
    if (len(cfg)!=1 or cfg[0].get('scene_injection_requested') is not False
            or cfg[0].get('position_injection_requested') is not False):
        raise ValueError('Expected controller-only configuration')
    samples = [e for e in events if e['kind']=='ranch' and e['frame']>=2000]
    expected = dict(scene=0x43,age=0,night=0,rupees=99,song=1,ocarina=8,owned=0,race=0,cheats=0)
    if len({s['frame'] for s in samples})<4 or samples[-1]['frame']<2250:
        raise ValueError('Insufficient gameplay evidence')
    for s in samples:
        if not expected.items() <= s.items():
            raise ValueError(f'Unexpected pre-rental state {s}')
    return len(samples)


def main():
    conf = json.loads(Path('private/qa-local.json').read_text())
    prefix, ref = Path(conf.get('prefix','/usr')).resolve(), Path(conf['ref']).resolve()
    sys.path.insert(0,str(ref/'scripts'))
    from emulator_fixture import configuration
    rom = Path(conf['rom']).resolve()
    game = rom.read_bytes()
    target = json.loads(Path('remaster/ootfa-us12-remastered.json').read_text())['sha256']
    if hashlib.sha256(game).hexdigest()!=target:
        raise ValueError('Expected the verified 1.2 Remastered image')
    linker = Path(conf['linker']).read_text()
    raw = Path(conf['save']).read_bytes()
    prepared = pre_rental(raw)
    folder = Path(tempfile.mkdtemp(prefix='ranch-',dir=Path('private').resolve()))
    print('Private results',folder,flush=True)
    (folder/'config').mkdir()
    save = folder/'data/mupen64plus/save'
    save.mkdir(parents=True)
    (folder/'before.sra').write_bytes(prepared)
    md5 = hashlib.md5(game).hexdigest()[:8].upper()
    (save/f'THE LEGEND OF ZELDA-{md5}.sra').write_bytes(prepared)
    (folder/'scene.txt').write_text(configuration(linker))
    (folder/'input.c').write_text(observe((ref/'native/scripted_input.c').read_text(),linker))
    subprocess.run(['cc','-O2','-fPIC','-shared','input.c','-o','input.so','-ldl'],cwd=folder,check=True)
    lib = prefix/'lib/x86_64-linux-gnu'
    env = {k:v for k,v in os.environ.items() if not k.startswith(('OOTFA_', 'QA_')) and k!='RIDE'}
    env.update(XDG_DATA_HOME=str(folder/'data'),SDL_VIDEODRIVER='offscreen',LIBGL_ALWAYS_SOFTWARE='1',
               LP_NUM_THREADS='2',LD_LIBRARY_PATH=str(lib),OOTFA_MEMORY_CONFIG=str(folder/'scene.txt'),
               OOTFA_MEMORY_TRACE=str(folder/'trace.jsonl'),OOTFA_INPUT_SCRIPT=str(QA/'ranch.txt'),
               OOTFA_FRAME_SHOTS='2020,2280')
    with (folder/'log').open('w') as log:
        subprocess.run([prefix/'games/mupen64plus','--corelib',lib/'libmupen64plus.so.2',
                        '--configdir',folder/'config','--datadir',prefix/'share/games/mupen64plus',
                        '--plugindir',lib/'mupen64plus','--gfx','mupen64plus-video-glide64mk2',
                        '--input',folder/'input.so','--audio','dummy','--nospeedlimit','--resolution','320x240',
                        '--set','Core[GbCameraVideoCaptureBackend1]=dummy',
                        '--set','Core[DisableExtraMem]=True','--set','Video-Glide64mk2[wrpAnisotropic]=False',
                        rom],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=240,check=True)
    count = validate([json.loads(line) for line in (folder/'trace.jsonl').read_text().splitlines()])
    print('Pre-rental state verified on boot, samples:',count)


if __name__ == '__main__':
    main()
