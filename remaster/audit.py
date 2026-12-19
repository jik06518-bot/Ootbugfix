"""Measure actual USA 1.2 changes against the already localized brown-map Plus."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

from ootfa.rom import extract_dma_file, read_dma_table
from .objects import banks


def check(ok, text):
    if not ok:
        raise ValueError(text)


def compare(original, result, tree, name):
    xml = ET.parse(tree/'assets/xml/objects'/f'{name}.xml')
    changed = {i for i,(a,b) in enumerate(zip(original,result)) if a!=b}
    check(len(original)==len(result) and changed, name)
    check_fields = dict(vertex_positions=0,normals=0,near=0,far=0,other_meshes=0,
                        textures=0,ci8_pixels=0,max_distance=0)
    for t in xml.iter():
        if not t.get('Offset','').startswith('0x') or not t.get('Name'):
            continue
        key = t.get('Name')
        start = int(t.get('Offset'),16)
        if t.tag=='Array' and key.endswith('Vtx'):
            stop = start + 16*int(t.get('Count'))
            if original[start:stop] == result[start:stop]:
                continue
            category = 'near' if key.endswith('NearVtx') else 'far' if key.endswith('FarVtx') else 'other_meshes'
            check_fields[category] += 1
            for addr in range(start,stop,16):
                a, b = original[addr:addr+16],result[addr:addr+16]
                check(a[6:12]==b[6:12] and a[15]==b[15],f'UV, flags or alpha at {key}')
                if a[:6]!=b[:6]:
                    check_fields['vertex_positions'] += 1
                    dist = math.dist(*(struct.unpack_from('>hhh',v) for v in (a,b)))
                    check(dist<=9+math.sqrt(3)/2,f'Rounding exceeded position cap at {key}')
                    check_fields['max_distance'] = max(check_fields['max_distance'],round(dist,3))
                if a[12:15]!=b[12:15]:
                    check_fields['normals'] += 1
                    x,y = (struct.unpack_from('bbb',v,12) for v in (a,b))
                    cosine = sum(i*j for i,j in zip(x,y))/(math.hypot(*x)*math.hypot(*y))
                    check(cosine>.96 and 125<=math.hypot(*y)<=127,f'Invalid normal at {key}')
        elif t.tag=='Texture' and t.get('Format') in ('rgba16','ci8','i8'):
            fmt = t.get('Format')
            stop = start + int(t.get('Width'))*int(t.get('Height'))*(2 if fmt=='rgba16' else 1)
            a,b = original[start:stop],result[start:stop]
            if a==b:
                continue
            check_fields['textures'] += 1
            if fmt=='rgba16':
                check(all((p&1)==(q&1) and (p&1 or p==q)
                          for (p,),(q,) in zip(struct.iter_unpack('>H',a),struct.iter_unpack('>H',b))),key)
            if fmt=='ci8':
                at = int(t.get('TlutOffset'),16)
                check(set(b)<=set(a),f'New color index at {key}')
                check(all(original[at+2*p+1]&1==result[at+2*q+1]&1 for p,q in zip(a,b)),key)
                check_fields['ci8_pixels'] += sum(p!=q for p,q in zip(a,b))
        else:
            continue
        changed.difference_update(range(start,stop))
    check(not changed,f'Non-material or non-vertex changes at {name}')
    return check_fields


def audit(tree, base, result):
    images = [base.read_bytes(),result.read_bytes()]
    tables = [read_dma_table(image,0x7960) for image in images]
    check(len(tables[0])==len(tables[1])==1510,'DMA size')
    total, stats = 0, {}
    for i,(a,b) in enumerate(zip(*tables)):
        check((a.vrom_start,a.vrom_end,a.is_compressed,a.is_syms) ==
              (b.vrom_start,b.vrom_end,b.is_compressed,b.is_syms),str(i))
        if i in (0,2) or a.is_syms:
            continue
        if i not in banks(True):
            x,y = [rom[e.rom_start:e.rom_end or e.rom_start+e.size] for rom,e in zip(images,(a,b))]
            check(x==y, f'Non-model DMA entry {i}')
            total += 1
            continue
        name, expected = banks(True)[i]
        x,y = [extract_dma_file(rom,entry) for rom,entry in zip(images,(a,b))]
        check(hashlib.sha256(x).hexdigest()==expected,name)
        stats[name] = compare(x,y,tree,name)
    return dict(base=hashlib.sha256(images[0]).hexdigest(),result=hashlib.sha256(images[1]).hexdigest(),
                other_payloads_identical=total,objects=stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree',type=Path)
    parser.add_argument('base',type=Path)
    parser.add_argument('result',type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())),indent=2))
