"""Private, accelerated USA 1.2 Plus regression runs. Run from the project root."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

import gate_run
import polish_run
from save_slots import damage_copies, verify_slots

qa = Path(__file__).resolve().parent
sides = {'gate': (None, 0x292), 'east': (1, 0x292), 'west': (2, 0x28E), 'south': (3, 0x28A)}
entrances = {'water': 0x10, 'heat': 0x147, 'magic': 0x211}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('test', choices=['classic','journey','hub','extra','polish','atelier','assist','wheel', 'tune', 'recover', 'save', 'quick', *entrances, 'box', 'view', 'normal', *sides])
parser.add_argument('save', type=Path, help='Mupen64Plus SRAM with a valid first slot')
parser.add_argument('linker', type=Path, help='matching Plus .map file')
parser.add_argument('ref', type=Path, help='pinned OoTFA source')
parser.add_argument('--rom', type=Path, default=Path('private/ootfa-us12-plus.z64'))
parser.add_argument('--prefix', type=Path, default=Path('/usr'), help='Debian Mupen64Plus prefix')
parser.add_argument('--small', action='store_true', help='disable Expansion Pak')
parser.add_argument('--model', type=int, choices=range(5),default=0)
parser.add_argument('--child',action='store_true')
parser.add_argument('--area',choices=polish_run.AREAS)
args = parser.parse_args()
if args.area and args.test!='polish': parser.error('--area requires polish')
if args.test not in ('atelier','polish') and (args.child or args.model): parser.error('--model and --child require atelier or polish')
sys.path.insert(0, str(args.ref/'scripts'))
from emulator_fixture import configuration

def word_swap(data):
    return bytearray().join(data[i:i+4][::-1] for i in range(0,len(data),4))

def prepare(data):
    if len(data) != 32768:
        raise ValueError('Expected 32 KiB Mupen64Plus SRAM')
    buf = word_swap(data)
    # Make the shortcut and camera checks independent of the original options.
    marker = {'view': 0x7F, 'normal': 0x60}.get(args.test, 0x78)
    buf[12:16] = bytes([marker, 6, 248, marker ^ 6 ^ 248 ^ 0xA9])
    for n in (0, 3):
        start = 0x20 + n*0x1450
        slot = memoryview(buf)[start:start+0x1354]
        def checksum():
            return sum(struct.unpack('>2473H',slot[:0x1352])) & 65535
        if slot[0x1C:0x22] != b'ZELDAZ' or checksum() != int.from_bytes(slot[0x1352:], 'big'):
            raise ValueError('Expected valid first slot and backup')
        struct.pack_into('>IIH', slot, 4, 0, 0, 0x71C0)  # adult, day, normal spawn
        struct.pack_into('>H', slot, 0x66, 0x43)  # Temple of Time
        slot[0x7B] = 8
        struct.pack_into('>H', slot, 0x9C, 0x7102)
        struct.pack_into('>H', slot, 0x70, 0x1102)
        slot[0x68] = 0x3C
        if args.test in ('atelier','polish') and args.child:
            struct.pack_into('>I',slot,4,1)
            struct.pack_into('>H',slot,0x66,0x34)
            slot[0x68]=0x3B
        if args.test=='journey':
            # Exercise the native award textures using this disposable slot only.
            struct.pack_into('>HH',slot,0x2e,0xb0,0xb0)
            struct.pack_into('>I',slot,0xa4,0x1C33E3)
            struct.pack_into('>H',slot,0xd0,37)
        if args.test in ('journey','polish','atelier','assist','wheel'):
            # Bow / nuts / bombs. The first two bottles have identical contents.
            slot[0x69:0x6F] = bytes([3,1,2,3,1,2])
            slot[0x74:0x8C] = bytes([0xff,1,2,3,4,5,0xff,8,9,11,12,13,
                                     0xff,15,0xff,17,18,19,20,20,21,24,45,0xff])
            if args.test=='polish':
                slot[0x74+6] = 6   # slingshot
                slot[0x74+12] = 14  # boomerang
                if args.child:
                    slot[0x69] = slot[0x6c] = 6
            if args.test in ('polish','atelier','assist'):
                slot[0x8e] = 17  # bombs on a private copy
        if args.test in entrances:
            struct.pack_into('>HH', slot, 0x2E, 0x100, 0x100)  # 16 hearts
            if args.test == 'magic':
                slot[0x3A] = 1  # single magic meter
                slot[0x32:0x34] = bytes([1, 32])
                slot[0x81] = slot[0x69] = 0x0F  # Lens of Truth on C-left
                slot[0x6C] = 0x0D
        struct.pack_into('>H', slot, 0x1352, checksum())
    if args.test in ('recover', 'save'):
        damage_copies(buf)
    return word_swap(buf)

def verify(trace):
    def events(kind):
        return [r for r in trace if r['kind'] == kind]
    states = events('horse')
    if args.test in ('recover', 'save'):
        assert any(r['scene'] == 0x43 and r['frame'] >= 1980 for r in states)
        verify_slots(word_swap(initial), word_swap(save_path.read_bytes()), args.test == 'save')
    elif args.test == 'classic':
        flags = {r['frame']:r for r in events('flags')}
        base = flags[2190]['options']
        assert flags[2430]['options']==base ^ 1
        assert flags[2670]['options']==base ^ 16
        assert flags[3060]['options']==base
        assert any(r['scene']==0x43 and r['frame']>=4800 for r in states)
        assert flags[5160]['open']==1 and flags[5970]['open']==0
        assert flags[5340]['look']==1 and flags[5880]['look']==0
        assert word_swap(save_path.read_bytes())[0x20:]==word_swap(initial)[0x20:], 'Save records changed'
    elif args.test == 'journey':
        journey_run.verify(trace)
        assert save_path.read_bytes()==initial, 'Unexpected change to test SRAM'
    elif args.test == 'hub':
        hub_run.verify(trace)
        assert save_path.read_bytes()==initial, 'Unexpected change to test SRAM'
    elif args.test == 'extra':
        flags = {r['frame']:r['open'] for r in events('flags')}
        wardrobe = {r['frame']:r for r in events('atelier')}
        for at,expected in [(960,0),(1680,0),(1950,0),(2010,1),(2220,1),
                            (2310,0),(2400,1),(2520,0),(2640,0)]:
            assert flags[at] == expected, (at,flags[at])
        assert wardrobe[2010]['values']==[0]*10
        assert wardrobe[2100]['values']==[1]+[0]*9
        assert wardrobe[3900]['model']==1
        assert not any(e['error'] for e in wardrobe.values())
        assert any(e['frame']>=3840 and e['scene']==0x43 for e in states)
        assert save_path.read_bytes()==initial, 'Unexpected change to test SRAM'
    elif args.test == 'polish':
        polish_run.verify(trace,args.model,args.child,args.area,polish_run.delay(linker))
    elif args.test == 'atelier':
        import atelier_run
        atelier_run.verify(trace,args.model,args.child)
    elif args.test == 'assist':
        options = {e['frame']:e['values'] for e in events('assist')}
        slots = {e['frame']:e for e in events('wheel')}
        assert options[2400] == [0]*6
        assert options[3390] == options[3480] == options[4680] == [1]*6
        assert options[5280] == [0]*6
        for at in [3990,4080,4260]:
            assert slots[at]['ticks'] == slots[4020]['ticks']
        assert slots[4350]['buttons'] == 0x3c030114 and slots[4350]['slots'] == 0x030112
        assert slots[4680]['buttons'] == 0x3c0301ff and slots[4680]['slots'] == 0x0301ff
    elif args.test == 'wheel':
        samples = {e['frame']:e for e in events('wheel')}
        assert [r['entrance'] for r in events('injected_scene_transition')] == [0xCD]
        for a,b in [(2310,2370),(2550,2640),(3930,3990),(4170,4230)]:
            assert samples[a]['ticks'] == samples[b]['ticks'], (a,b)
        assert samples[2640]['ticks'] < samples[2730]['ticks']
        assert samples[4230]['ticks'] < samples[4320]['ticks']
        # The Temple forbids bombs. Equip a bottle on C-right, cancel with B,
        # release at neutral, then equip bombs and ocarina in Hyrule Field.
        for at,buttons,slots in [(2220,0x3c030102,0x030102), (2430,0x3c030102,0x030102),
                                 (2730,0x3c030114,0x030112), (3000,0x3c030114,0x030112),
                                 (3150,0x3c030114,0x030112), (4080,0x3c030214,0x030212),
                                 (4320,0x3c080214,0x070212)]:
            assert (samples[at]['buttons'],samples[at]['slots']) == (buttons,slots), (at,samples[at])
        flags = {r['frame']:(r['cheats'],r['open']) for r in events('flags')}
        assert all(flags[at] == (0,1) for at in (4680,4770,4890))
    elif args.test == 'box':
        flags = {r['frame']:(r['cheats'],r['look'],r['open']) for r in events('flags')}
        for at, val in {2040:(0,0,0), 3660:(255,4,1), 3990:(255,4,0),
                        4380:(255,4,1), 4470:(0,0,1), 4770:(0,0,0)}.items():
            assert flags[at] == val, (at, flags[at])
        assert [r['boots'] for r in states if r['frame'] in (2040,2160,2280,2400)] == [2,1,3,1]
        assert any(r['frame'] > 4850 and r['text_id'] == 0x86E for r in events('observation'))
    elif args.test == 'tune':
        tuning = {r['frame']: r['values'] for r in events('tuning')}
        assert tuning[2040] == [0] * 6
        for at in (3510, 4020, 4800):
            assert tuning[at] == [1,2,1,1,3,2], (at, tuning[at])
        assert tuning[4890] == tuning[5280] == [0] * 6
        assert all(r['options'] == 1784 and not r['cheats'] for r in events('flags') if r['frame'] >= 2040)
    elif args.test == 'quick':
        views = {r['frame']: r['view'] for r in events('camera')}
        flags = {r['frame']: (views[r['frame']], r['options'], r['cheats'], r['open'])
                 for r in events('flags') if r['frame'] in views}
        # Wide view, lower contrast and double damage persist across closing pause.
        # R on a settings page must restore the snapshot without disabling life.
        for at, val in {2040:(24,1784,0,0), 2640:(24,1784,1,1), 2820:(25,1784,1,1),
                        2910:(25,1776,1,1), 3090:(25,9968,1,1), 3360:(25,9968,1,0),
                        3750:(25,9968,1,1), 3870:(24,1784,1,1), 4110:(24,1784,0,1),
                        4410:(24,1784,0,0)}.items():
            assert flags[at] == val, (at, flags[at])
    elif args.test in entrances:
        assert [r['entrance'] for r in events('injected_scene_transition')] == [entrances[args.test]]
        samples = {r['frame']: r for r in events('status')}
        codes = {r['frame']: r['cheats'] for r in events('flags')}
        scene, code = {'water': (5,4), 'heat': (97,8), 'magic': (85,2)}[args.test]
        assert codes[3150] == 0 and codes[4320] == code
        assert samples[4800]['scene'] == scene and samples[4800]['hp'] == 256
        assert codes[5310] == 0 and samples[6360]['hp'] == 256
        if args.test == 'magic':
            assert samples[3150]['magic'] == 32
            for at in range(4320, 4891, 30):
                r = samples[at]
                assert r['state'] == 7 and r['magic'] == r['capacity'] == 48, r
            assert samples[5670]['state'] == 7 and 0 < samples[5670]['magic'] < 48
            assert samples[5760]['state'] == 0 and samples[5760]['magic'] == samples[6360]['magic']
        else:
            assert samples[3150]['timer'] == 4 and samples[3150]['seconds'] > samples[3240]['seconds']
            assert all(samples[at]['timer'] == 0 for at in range(4140, 4801, 30))
            assert samples[5640]['timer'] == samples[5940]['timer'] == 4
            assert samples[5940]['seconds'] < samples[5640]['seconds']
            if args.test == 'water':
                assert samples[6360]['timer'] == 0
                def depth(at):
                    return struct.unpack('>f', struct.pack('>I', samples[at]['depth']))[0]
                assert [samples[at]['boots'] for at in (2880,3150,4320,6360)] == [1,2,2,1]
                assert depth(2880) < 60 and depth(4320) > 130 and depth(6360) < 60
    elif args.test in ('view','normal'):
        cameras = {r['frame']: r for r in events('camera')}
        enabled = args.test == 'view'
        def sample(at):
            r = cameras[at]
            assert r['view'] == (31 if enabled else 0) and r['mode'] == 0
            x, z, ex, ez, fov = struct.unpack('>5f',struct.pack('>5I',*r['pos'],r['fov']))
            yaw = math.degrees(math.atan2(x-ex,z-ez))
            return fov, abs((yaw-r['yaw']*360/65536+180)%360-180)
        assert abs(sample(2000)[0] - (66 if enabled else 60)) < 0.1
        assert sample(2210)[1] > 45
        assert (sample(2270)[1] < 5) if enabled else (sample(2270)[1] > 15)
        assert cameras[3300]['setting'] == 0x18 and abs(sample(3300)[0]-60) < 0.1
        assert sample(3300)[1] > 45  # balcony camera keeps its authored direction
    else:
        side, entry = sides[args.test]
        assert [r['entrance'] for r in events('injected_scene_transition')] == [0x4CE]
        if side is None:
            gate_run.verify_ride(trace)
        else:
            assert [r['side'] for r in events('approach')] == [side]
        assert any(r['scene']==99 and not r['owned'] and not r['age'] and r['state']==0x8046 for r in states)
        assert any(r['scene']==81 and r['owned'] and r['frame']>=6200 for r in states)
        final = events('observation')[-1]
        assert final['frame']>=6300 and final['scene']==81 and final['entrance']==entry
        assert final['transition']==0 and (final['player_state'] & (1<<23))
    print(args.test, 'passed', args.rom)

if not __debug__:
    raise RuntimeError('Assertions must be enabled')
linker = args.linker.read_text()
rom = args.rom.read_bytes()
if rom[59:64] != b'CZLE\x02':
    raise ValueError('Expected USA Rev 2')
folder = Path(tempfile.mkdtemp(prefix='qa-',dir=Path('private').resolve()))
print('Private results',folder,flush=True)
save = folder/'data/mupen64plus/save'
save.mkdir(parents=True)
(folder/'config').mkdir()
save_path = save/('THE LEGEND OF ZELDA-'+hashlib.md5(rom).hexdigest()[:8].upper()+'.sra')
initial = prepare(args.save.read_bytes())
save_path.write_bytes(initial)
shutil.copyfile(args.ref/'native/scripted_input.c',folder/'input.c')
subprocess.run(['git','apply','--no-index',qa/'observer.patch'],cwd=folder,check=True)
subprocess.run(['cc','-O2','-fPIC','-shared','input.c','-o','observer.so','-ldl'],cwd=folder,check=True)
env = os.environ.copy()
env.pop('RIDE',None)
for key, name in [('CHEATS','gOotfaCheats'),('STYLE','gOotfaOutfit'),('OPEN','gOotfaBoxOpen'),('FLAGS','gOotfaOptions')]:
    env['QA_'+key] = re.search(r'0x([0-9a-f]+) +'+name+r'\b',linker)[1]
if args.test in ('recover', 'save'):
    cfg = configuration(linker)
    script = 'save.txt'
    shots = '1300,1900,2090' if args.test == 'recover' else '2200,2500,2680,2870,3250'
elif args.test == 'classic':
    cfg = configuration(linker)
    script = 'classic.txt'
    shots = ('1840,2200,2430,2590,2830,2910,2990,3070,3440,4840,5180,5340,5410,5480,5550,5620,5690,'
             '5750,5811,5880,5960,6160')
elif args.test == 'tune':
    cfg = configuration(linker)
    env['QA_TUNE'] = re.search(r'0x([0-9a-f]+) +gOotfaTune\b',linker)[1]
    script, shots = 'tune.txt', '2230,2870,2990,3110,3230,3350,3500,3790,4070,4160,4800,4890,5310'
elif args.test in ('journey','hub','extra'):
    if ' Atelier_Open' not in linker:
        parser.error('extra needs the Extras file-select build')
    cfg = configuration(linker)
    for key,symbol in [('OPEN','gAtOpen'),('ATELIER','gAt'),('SLOTS','gAtPad'),('PROFILE','gAtPrevious'),
                       ('MUTED','gAtMuted'),('SPRINT','gAtSprint'),('ERROR','gAtError')]:
        env['QA_'+key] = re.search(r'0x([0-9a-f]+) +'+symbol+r'\b',linker)[1]
    if args.test=='journey':
        import journey_run
        env['QA_WHEEL']='1'
        for key,symbol in [('NEXT','gNx'),('JOURNAL','gNxJournal')]:
            env['QA_'+key] = re.search(r'0x([0-9a-f]+) +'+symbol+r'\b',linker)[1]
        script,shots=journey_run.script(folder)
    elif args.test=='hub':
        import hub_run
        script,shots=hub_run.script(folder,env,linker)
    else:
        script, shots = 'extra.txt', '480,750,1050,1660,1770,1860,1950,2020,2110,2200,2310,2400,2520,2630,2870,3960'
elif args.test == 'polish':
    cfg = configuration(linker, window=tuple(t+polish_run.delay(linker) for t in (2800,3110)),
                        source_scene=0x34 if args.child else 0x43,
                        entrance=polish_run.AREAS[args.area][0]) if args.area else configuration(linker)
    script, shots = polish_run.script(folder,env,linker,args.model,args.child,args.area)
elif args.test == 'atelier':
    import atelier_run
    cfg = configuration(linker)
    script, shots = atelier_run.inputs(folder,env,linker,args.model)
elif args.test == 'assist':
    cfg = configuration(linker)
    env['QA_ASSIST'] = re.search(r'0x([0-9a-f]+) +gFaAssist\b',linker)[1]
    env['QA_WHEEL'] = '1'
    script, shots = 'assist.txt', '2700,2910,3030,3270,3390,3425,3480,3760,4050,4290,4350,4580,4680,5150,5200,5280,5660'
elif args.test == 'wheel':
    cfg = configuration(linker, window=(3220,3510), source_scene=0x43, entrance=0xCD)
    env['QA_WHEEL'] = '1'
    script, shots = 'wheel.txt', '2210,2290,2350,2430,2500,2590,2650,2760,2880,3000,3110,3820,3980,4080,4210,4310,4680,4780,4920'
elif args.test == 'quick':
    cfg = configuration(linker)
    env['QA_VIEW'] = re.search(r'0x([0-9a-f]+) +gOotfaView\b',linker)[1]
    script, shots = 'quick.txt', '2600,2720,2920,3110,3380,3680,3790,3880,3950,4050,4120,4440'
elif args.test in entrances:
    env['QA_HAZARD'] = '1'
    cfg = configuration(linker, window=(2650,3250), source_scene=0x43, entrance=entrances[args.test])
    script, shots = args.test+'.txt', '2070,2730,2900,3050,3300,3600,3900,4100,4400,4900,5190,5600,5900,6100,6490'
elif args.test in ('view','normal'):
    cfg = configuration(linker, window=(2650,3250), source_scene=0x43, entrance=0x211)
    env['QA_VIEW'] = re.search(r'0x([0-9a-f]+) +gOotfaView\b',linker)[1]
    script, shots = 'camera.txt', '2000,2210,2270,2370,2840,3050,3150,3210,3300,3500'
elif args.test == 'box':
    cfg = configuration(linker)
    script, shots = 'cheat-box.txt', '2620,3670,3980,4360,4490,4770,4990,5230'
else:
    cfg = configuration(linker, window=(2650,3250), source_scene=0x43, entrance=0x4CE)
    if args.test == 'gate':
        script, shots = gate_run.script(folder)
    else:
        env['RIDE'] = str(sides[args.test][0])
        script, shots = 'escape.txt', '4950,5040,5110,5160,5210,5260,5310,5410,5500,5650,5900,6100,6300'
(folder/'scene.txt').write_text(cfg)
lib = args.prefix/'lib/x86_64-linux-gnu'
# Earlier profiles reset on an R tap and have only four tabs.
if ' gFaAssist' in linker and args.test in ('quick','tune','box','water','magic','heat'):
    lines = []
    for line in (qa/script).read_text().splitlines():
        start, stop, keys, x, y = line.split()
        if keys == '1000':
            stop = str(int(start)+23)
        if args.test == 'quick' and start == '3940' and ' gFaBlade' in linker:
            lines.append('3920 3926 0020 0 0')
        if args.test == 'quick' and start == '3980':
            lines.append('3960 3966 0020 0 0')
        lines.append(' '.join([start, stop, keys, x, y]))
    script = folder/'hold.txt'
    script.write_text('\n'.join(lines)+'\n')
if args.test == 'assist' and ' gAtPrevious' in linker:
    # Atelier uses L+R, a third page for bottles and A to confirm clearing.
    lines = []
    for line in (qa/script).read_text().splitlines():
        start, stop, keys, x, y = line.split()
        if ' gFaBlade' in linker and start in ('2760','5190'):
            at = int(start) - 42  # pass the new Controls tab
            lines.append(f'{at} {at+6} 0100 0 0')
        if start in ('3950','4400'): keys='3000'
        if start == '4170':
            lines.append('4140 4146 1000 0 0')
            x,y='0','70'
        if start == '4620': keys='0080'
        lines.append(' '.join([start, stop, keys, x, y]))
    script = folder/'assist-pages.txt'
    script.write_text('\n'.join(lines)+'\n')
env.update(OOTFA_MEMORY_CONFIG=str(folder/'scene.txt'),OOTFA_MEMORY_TRACE=str(folder/'trace.jsonl'),
           OOTFA_INPUT_SCRIPT=str(qa/script),OOTFA_FRAME_SHOTS=shots,SDL_VIDEODRIVER='offscreen',
           XDG_DATA_HOME=str(folder/'data'),LIBGL_ALWAYS_SOFTWARE='1',LP_NUM_THREADS='2',
           LD_LIBRARY_PATH=str(lib)+':'+env.get('LD_LIBRARY_PATH',''))
with (folder/'log').open('w') as log:
    subprocess.run([args.prefix/'games/mupen64plus','--corelib',lib/'libmupen64plus.so.2',
                    '--configdir',folder/'config','--datadir',args.prefix/'share/games/mupen64plus',
                    '--plugindir',lib/'mupen64plus','--gfx','mupen64plus-video-glide64mk2',
                    '--input',folder/'observer.so','--audio','dummy','--emumode','2','--nospeedlimit',
                    '--resolution','320x240','--set','Core[GbCameraVideoCaptureBackend1]=dummy',
                    '--set','Core[DisableExtraMem]='+str(args.small),args.rom],
                   env=env,stdout=log,stderr=subprocess.STDOUT,timeout=420,check=True)
verify([json.loads(line) for line in (folder/'trace.jsonl').read_text().splitlines()])
