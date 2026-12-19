"""Private age/equipment capture for either US revision. Inspect the resulting frames."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile


def swap(data):
    return bytearray().join(data[i:i+4][::-1] for i in range(0,len(data),4))


def prepare(raw, child):
    if len(raw) != 32768:
        raise ValueError('Expected Mupen SRAM')
    buf = swap(raw)
    for n in (0,3):
        start = 32 + n*0x1450
        data = memoryview(buf)[start:start+0x1354]
        def checksum():
            return sum(struct.unpack('>2473H',data[:-2])) & 65535
        if data[28:34] != b'ZELDAZ' or checksum() != int.from_bytes(data[-2:],'big'):
            raise ValueError('Invalid first slot or backup')
        struct.pack_into('>IIH',data,4,int(child),0,0x71C0)
        struct.pack_into('>H',data,0x66,0x43)
        struct.pack_into('>H',data,0x9C,0x1133)
        struct.pack_into('>H',data,0x70,0x1111 if child else 0x1122)
        data[0x68] = 0x3B if child else 0x3C
        struct.pack_into('>H',data,0x1352,checksum())
    return swap(buf)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('rom', type=Path)
    p.add_argument('save', type=Path)
    p.add_argument('ref', type=Path)
    p.add_argument('--prefix',type=Path,default=Path('/usr'))
    p.add_argument('--child', action='store_true')
    p.add_argument('--video', choices=['glide64mk2','rice'], default='glide64mk2')
    p.add_argument('--small', action='store_true')
    p.add_argument('--scale', type=int, choices=[1,2,3], default=1)
    p.add_argument('--no-anisotropic', action='store_true')
    args = p.parse_args()
    settings = []
    if args.no_anisotropic:
        if args.video != 'glide64mk2':
            p.error('--no-anisotropic applies to Glide64mk2')
        settings = ['--set','Video-Glide64mk2[wrpAnisotropic]=False']
    folder = Path(tempfile.mkdtemp(prefix='gear-',dir=Path('private').resolve()))
    print(folder,flush=True)
    lib = args.prefix/'lib/x86_64-linux-gnu'
    save = folder/'data/mupen64plus/save'
    save.mkdir(parents=True)
    (folder/'config').mkdir()
    md5 = hashlib.md5(args.rom.read_bytes()).hexdigest()[:8].upper()
    (save/f'THE LEGEND OF ZELDA-{md5}.sra').write_bytes(prepare(args.save.read_bytes(),args.child))
    subprocess.run(['cc','-O2','-fPIC','-shared',args.ref/'native/scripted_input.c',
                    '-o',folder/'input.so','-ldl'],check=True)
    shots = '570,1280,1990,2130,2280,2350,2610,2780,2960,3140,3430'
    env = os.environ.copy()
    for k in ('OOTFA_MEMORY_CONFIG','OOTFA_MEMORY_TRACE'):
        env.pop(k,None)
    env.update(XDG_DATA_HOME=str(folder/'data'), SDL_VIDEODRIVER='offscreen',
               LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='2',LD_LIBRARY_PATH=str(lib),
               OOTFA_INPUT_SCRIPT=str(Path(__file__).with_name('equipment.txt').resolve()),
               OOTFA_FRAME_SHOTS=shots)
    with (folder/'log').open('w') as log:
        subprocess.run([args.prefix/'games/mupen64plus','--corelib',lib/'libmupen64plus.so.2',
                        '--configdir',folder/'config','--datadir',args.prefix/'share/games/mupen64plus',
                        '--plugindir',lib/'mupen64plus','--gfx','mupen64plus-video-'+args.video,
                        '--input',folder/'input.so','--audio','dummy','--nospeedlimit','--resolution',
                        f'{320*args.scale}x{240*args.scale}', *settings,
                        '--set','Core[GbCameraVideoCaptureBackend1]=dummy',
                        '--set','Core[DisableExtraMem]='+str(args.small),args.rom],
                       env=env,stdout=log,stderr=subprocess.STDOUT,timeout=420,check=True)
    if len(list((folder/'data/mupen64plus/screenshot').glob('*.png'))) != len(shots.split(',')):
        raise ValueError('Incomplete capture')
    print('Captured',args.rom,'child' if args.child else 'adult')
