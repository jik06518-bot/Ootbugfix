"""Reapply published BPS with Flips and compare protected areas to Persian originals."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from ootfa.rom import extract_dma_file, read_dma_table
from ootfa.checksum import verify_crc6105
from .map_ink import START, SIZE, COUNT, recolor, labels
from .objects import banks
from .build import REVISIONS
from plus_assets import forest_labels


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_banks(before, after, offset, plus, models, rename, ref):
    old, new = (read_dma_table(image,offset) for image in (before,after))
    require(len(old) == len(new) == 1510 and len(before) == len(after), 'Image layout')
    require(verify_crc6105(after), 'CRC6105')
    changed = set()
    for i, (a,b) in enumerate(zip(old,new)):
        require((a.vrom_start,a.vrom_end,a.is_compressed,a.is_syms) ==
                (b.vrom_start,b.vrom_end,b.is_compressed,b.is_syms), f'DMA {i}')
        if i in (0,2) or a.is_syms:
            continue
        def chunk(rom, entry):
            return rom[entry.rom_start:entry.rom_end or entry.rom_start+entry.size]
        if chunk(before,a) != chunk(after,b):
            changed.add(i)
    expected = {16,33}
    if models:
        expected.update(banks(plus))
    if rename:
        expected.add(910)
    require(expected == changed, f'Unexpected bank changes: {changed ^ expected}')
    require(recolor(extract_dma_file(before,old[33])) == extract_dma_file(after,new[33]),
            'Map overlay changed beyond three color bytes')
    src = extract_dma_file(before,old[16])
    if rename:
        src = forest_labels(16,src,ref)
        require(forest_labels(910,extract_dma_file(before,old[910]),ref) == extract_dma_file(after,new[910]),
                'Forest title')
    dst = extract_dma_file(after,new[16])
    require(labels(src,plus) == dst, 'Map glyph data')
    for n in range(COUNT):
        start = START + n*SIZE
        for a,b in zip(src[start:start+SIZE],dst[start:start+SIZE]):
            original = a >> 4 if plus else a & 15
            require((b >> 4) == 15 and (b & 15) >= original and bool(b & 15) == bool(original),
                    f'Invalid foreground or missing stroke in label {n}')


def verify(args):
    folder = Path(__file__).parent
    maps = json.loads((folder/'map.json').read_text())
    seen = set()
    with tempfile.TemporaryDirectory(dir='private') as temp:
        fa, out = Path(temp)/'fa.z64',Path(temp)/'out.z64'
        def apply(patch, src, dst):
            subprocess.run([args.flips,'--apply',patch,src,dst],stdout=subprocess.PIPE,check=True)
            return dst.read_bytes()
        cases = [('12','alpha3'),('12','plus')]
        if args.include_us10:
            cases.append(('10','alpha3'))
        for version, edition in cases:
            clean = Path('private')/f'us{version}.z64'
            patch = (args.ref/'patches/ootfa-cluster-v0.8-alpha3/sample.bps' if version=='10'
                     else Path(f'ootfa-us12-{edition}.bps'))
            before = apply(patch,clean,fa)
            jobs = [maps[f'us{version}-{edition}']]
            if version == '10' or edition == 'plus':
                jobs.append(json.loads((folder/f'ootfa-us{version}-remastered.json').read_text()))
            brown = Path(temp)/'brown.z64'
            for model, report in enumerate(jobs):
                if model:
                    require(sha(brown.read_bytes())==report['map_base'], 'Map-only image hash')
                require(sha(before)==report['persian'] and sha(clean.read_bytes())==report['original'],
                        'Source hash')
                for name, info in report['patches'].items():
                    f = folder/name
                    require(sha(f.read_bytes())==info['sha256'] and f.stat().st_size==info['size'], name)
                    src, wrong = (fa,clean) if name.endswith('-addon.bps') else (clean,fa)
                    if name.endswith('-from-map.bps'):
                        src, wrong = brown, fa
                    after = apply(f,src,out)
                    require(sha(after) == report['sha256'], f'Flips result: {name}')
                    failed = subprocess.run([args.flips,'--apply',f,wrong,Path(temp)/'wrong.z64'],
                                            capture_output=True)
                    require(failed.returncode!=0, f'Accepted wrong source: {name}')
                    print(name, 'OK',flush=True)
                    seen.add(name)
                if not model:
                    brown.write_bytes(after)
                check_banks(before,after,REVISIONS[version][0],edition=='plus',model,
                            model and version=='10',args.ref)
    pattern = '*.bps' if args.include_us10 else 'ootfa-us12-*.bps'
    require(len(seen)==(10 if args.include_us10 else 6)
            and seen=={f.name for f in folder.glob(pattern)}, 'Patch set')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ref',type=Path)
    parser.add_argument('flips',type=Path)
    parser.add_argument('--include-us10', action='store_true',help='also verify the optional reference build')
    verify(parser.parse_args())
