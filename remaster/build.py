"""Generate optional Persian graphics patches from the user's two verified N64 images."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import crunch64
from ootfa.bps import apply_patch
from ootfa.checksum import fix_crc6105, verify_crc6105
from ootfa.rom import extract_dma_file, read_dma_table
from .objects import banks, transform
from . import map_ink
from plus_assets import forest_labels

REVISIONS = {
    '10': (0x7430, 'c916ab315fbe82a22169bff13d6b866e9fddc907461eb6b0a227b82acdf5b506',
           '4ebb9c8dd033d00c74814bb56d7fe1ecd0fbc17254ed0c2090230e7e8cb1ae46'),
    '12': (0x7960, '49acd3885f13b0730119b78fb970911cc8aba614fe383368015c21565983368d',
           'e98d219588e318b852089a80c6f7e2dc0e224f2e7b80838cf787ad49ff79fecc'),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def end(entry):
    return entry.rom_end or entry.rom_start + entry.size


def verify(before, after, offset, updates, rename):
    objects = banks(not rename)
    old = read_dma_table(before,offset)
    new = read_dma_table(after,offset)
    if (len(before) != len(after) or len(old) != len(new) or before[:16] != after[:16]
            or before[24:offset] != after[24:offset] or not verify_crc6105(after)):
        raise ValueError('Header, image size, DMA entry count or CRC mismatch')
    if set(updates) != (set(objects) | ({910} if rename else set())) or old[:min(objects)] != new[:min(objects)]:
        raise ValueError('Unexpected bank set or addresses before the object table')
    if before[offset+16*len(old):old[min(objects)].rom_start] != after[offset+16*len(old):old[min(objects)].rom_start]:
        raise ValueError('Changed bytes between DMA records and object section')
    for i, (a,b) in enumerate(zip(old,new)):
        if ((a.vrom_start, a.vrom_end, a.is_compressed) != (b.vrom_start, b.vrom_end, b.is_compressed)
                or a.is_syms != b.is_syms):
            raise ValueError(f'Virtual layout changed at {i}')
        if i in (0, 2) or a.is_syms:  # CRC in makerom and DMA physical pointers checked separately
            continue
        if i >= min(objects) and (b.rom_start != end(new[i-1]) or end(b)%16 or end(b)>len(after)):
            raise ValueError(f'Alignment, gap or overlap at {i}')
        if i in updates:
            ok = extract_dma_file(after,b) == updates[i]
        else:
            ok = after[b.rom_start:end(b)] == before[a.rom_start:end(a)]
        if not ok:
            raise ValueError(f'Payload mismatch at {i}')


def remaster(rom, revision, tree, ref):
    table, _, expected = REVISIONS[revision]
    if digest(rom) != expected or not verify_crc6105(rom):
        raise ValueError(f'Expected the pinned Persian US {revision} build')
    rename = revision == '10'
    rom = map_ink.apply(rom, table, plus=not rename, forest_ref=ref if rename else None)
    return pack_models(rom, table, tree, ref, rename)


def pack_models(rom, table, tree, ref, rename):
    """Pack native graphics after validating the exact input and applying the map palette."""
    entries = read_dma_table(rom,table)
    out = bytearray(rom)
    objects = banks(not rename)
    first = min(objects)
    start = entries[first].rom_start
    prev = cursor = start
    updates, report = {}, {}
    for i in range(first,len(entries)):
        e = entries[i]
        if e.is_syms or e.rom_start != prev or end(e) % 16:
            raise ValueError(f'Unexpected DMA layout at {i}')
        if i in objects or (rename and i == 910):
            if not e.is_compressed:
                raise ValueError('Expected Yaz0 graphics')
            original = extract_dma_file(rom, e)
            if i == 910:
                updates[i] = forest_labels(i, original, ref)
            else:
                updates[i], report[i] = transform(i,original,tree,extended=not rename)
            chunk = crunch64.yaz0.compress(updates[i])
            chunk += bytes(-len(chunk)%16)
        else:
            chunk = rom[e.rom_start:end(e)]
        stop = cursor + len(chunk)
        if stop > len(rom):
            raise ValueError('Insufficient padding in ROM')
        struct.pack_into('>II',out,table+16*i+8,cursor,stop if e.is_compressed else 0)
        out[cursor:stop] = chunk
        prev, cursor = end(e), stop
    if any(rom[j] != j % 256 for j in range(prev,cursor)):
        raise ValueError('Occupied trailing region')
    result = fix_crc6105(bytes(out))
    verify(rom,result,table,updates,rename)
    return result, dict(ink=map_ink.INK.hex(), labels=map_ink.COUNT, forest_renamed=rename,
                        banks=report, entries=len(entries), rom_growth=cursor-prev,
                        padding_left=len(rom)-cursor, sha256=digest(result))


def make_patches(revision, args):
    root = Path('private')
    _, expected, fa_hash = REVISIONS[revision]
    clean = root/f'us{revision}.z64'
    if digest(clean.read_bytes()) != expected:
        raise ValueError(f'Wrong original ROM {clean}')
    patch = (args.ref/'patches/ootfa-cluster-v0.8-alpha3/sample.bps' if revision == '10'
             else Path('ootfa-us12-plus.bps'))
    base = apply_patch(clean.read_bytes(),patch.read_bytes())
    result, report = remaster(base,revision,args.tree,args.ref)
    tag = f'ootfa-us{revision}-remastered'
    target = root/(tag+'.z64')
    if not target.is_file() or target.read_bytes() != result:
        target.write_bytes(result)
    print(tag,digest(result),report['rom_growth'],flush=True)
    if args.images_only:
        return
    map_base = map_ink.apply(base, REVISIONS[revision][0], revision == '12')
    report.update(original=expected, persian=fa_hash, map_base=digest(map_base), patches={})
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        fa = Path(tmp)/'fa.z64'
        fa.write_bytes(base)
        brown = Path(tmp)/'brown.z64'
        brown.write_bytes(map_base)
        for source,suffix in [(clean,''),(fa,'-addon'),(brown,'-from-map')]:
            name = tag+suffix+'.bps'
            f = Path(tmp)/name
            subprocess.run([args.flips,'--create','--exact','--bps',source,target,f],check=True)
            data = f.read_bytes()
            if apply_patch(source.read_bytes(),data) != result:
                raise ValueError(f'BPS round trip failed for {name}')
            report['patches'][name] = dict(sha256=digest(data), size=len(data))
            (Path('remaster')/name).write_bytes(data)
    Path('remaster',tag+'.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree',type=Path,help='pinned zeldaret/oot tree with asset XML')
    parser.add_argument('ref',type=Path,help='pinned Persian reference')
    parser.add_argument('flips',type=Path)
    parser.add_argument('--images-only',action='store_true')
    parser.add_argument('--revision',choices=list(REVISIONS),default='12')
    args = parser.parse_args()
    if subprocess.check_output(['git','-C',args.tree,'rev-parse','HEAD'],text=True).strip() != '9c488d1fc73b1706eeabaf6cda76798161ca1ede':
        raise ValueError('Use the zeldaret/oot revision in NEXT.md')
    make_patches(args.revision,args)
