"""Build independent Link-detail patches for two Persian USA 1.2 editions."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import crunch64
from ootfa.bps import apply_patch
from ootfa.rom import extract_dma_file,read_dma_table
from ootfa.checksum import fix_crc6105,verify_crc6105
from remaster.build import digest,end,REVISIONS
from .curves import curve
from .link_art import recolor
from .link_check import check_geometry

DMA=0x7960
EDITION={
    'field': ('extras/ootfa-us12-field.bps','85c428025e558d3b5e1dcd8885b409dadfeff7d7e25ee41bbea21a48e0eb2fc6'),
    'remastered': ('remaster/ootfa-us12-remastered.bps','190e3124a5cb67530eeac13f7eaa6206e432cf66476fd96609fc09a912231d3d'),
}
MODELS={
    498: ('gameplay_keep','gLink','12c431280ad3148f241dbdf41af5f0ea2ab7e2a16721364b3611d1aafc6f05da'),
    502: ('object_link_boy','gLinkAdult','232aff2b9dcc916faf195133ff66431acbc5cbb286c297bc71c96fb3a6bf8af2'),
    503: ('object_link_child','gLinkChild','fbc5bbef52557a3f1ec10fd2fcc3eb6cc63faafe4f09f66ebec2e3b4a1615d0b'),
}


def transform(blob,tree,index):
    obj,prefix,expected=MODELS[index]
    if digest(blob)!=expected:
        raise ValueError(f'Unexpected model {obj}')
    tags={t.get('Name'): t.attrib for t in ET.parse(tree/'assets/xml/objects'/f'{obj}.xml').iter()
          if t.get('Name') and t.get('Offset')}
    data=bytearray(blob)
    report=curve(data,tags,prefix) if index!=498 else {}
    if index!=498:
        check_geometry(blob,data,tags,prefix,report)
    report['material_bytes']=recolor(data,tags,prefix)
    if len(data)!=len(blob) or blob==data:
        raise ValueError(obj)
    return bytes(data), report


def repack(base,tree):
    old=read_dma_table(base,DMA)
    out=bytearray(base)
    cursor=old[min(MODELS)].rom_start
    changes,report={},{}
    for i in range(min(MODELS),len(old)):
        entry=old[i]
        if entry.is_syms or entry.rom_start!=end(old[i-1]) or end(entry)%16:
            raise ValueError(f'Bad DMA layout at {i}')
        if i in MODELS:
            if not entry.is_compressed:
                raise ValueError(i)
            changes[i],report[i]=transform(extract_dma_file(base,entry),tree,i)
            chunk=crunch64.yaz0.compress(changes[i])
            chunk+=bytes(-len(chunk)%16)
        else:
            chunk=base[entry.rom_start:end(entry)]
        stop=cursor+len(chunk)
        if stop>len(base):
            raise ValueError('Insufficient padding')
        struct.pack_into('>II',out,DMA+16*i+8,cursor,stop if entry.is_compressed else 0)
        out[cursor:stop]=chunk
        cursor=stop
    if any(base[i]!=i%256 for i in range(end(old[-1]),cursor)):
        raise ValueError('Occupied tail')
    for i in range(cursor,end(old[-1])):
        out[i]=i%256
    result=fix_crc6105(bytes(out))
    new=read_dma_table(result,DMA)
    if len(base)!=len(result) or not verify_crc6105(result) or len(old)!=len(new) or len(new)!=1510:
        raise ValueError('Bad rebuilt image')
    for i,(a,b) in enumerate(zip(old,new)):
        if (a.vrom_start,a.vrom_end,a.is_compressed,a.is_syms)!=(b.vrom_start,b.vrom_end,b.is_compressed,b.is_syms):
            raise ValueError(f'Virtual layout changed at {i}')
        if i in (0,2) or a.is_syms:
            continue
        if i>=min(MODELS) and (b.rom_start!=end(new[i-1]) or end(b)%16 or end(b)>len(result)):
            raise ValueError(f'Alignment error at {i}')
        if i in changes:
            ok=extract_dma_file(result,b)==changes[i]
        else:
            ok=base[a.rom_start:end(a)]==result[b.rom_start:end(b)]
        if not ok:
            raise ValueError(f'Bad payload at {i}')
    return result,dict(objects=report,unused_bytes=len(result)-cursor,sha256=digest(result))


def build(args):
    if subprocess.check_output(['git','-C',args.tree,'rev-parse','HEAD'],text=True).strip()!='9c488d1fc73b1706eeabaf6cda76798161ca1ede':
        raise ValueError('Unexpected tree')
    clean=Path('private/us12.z64').read_bytes()
    if digest(clean)!=REVISIONS['12'][1]:
        raise ValueError('Expected US 1.2')
    reports={}
    for edition,(original,expected) in EDITION.items():
        base=apply_patch(clean,Path(original).read_bytes())
        if digest(base)!=expected or not verify_crc6105(base):
            raise ValueError(edition)
        result,r=repack(base,args.tree)
        target=Path(f'private/link-{edition}.z64')
        if not target.exists() or target.read_bytes()!=result:
            target.write_bytes(result)
        print(edition,r['sha256'],r['unused_bytes'],flush=True)
        if args.images_only:
            continue
        r['patches']={}
        with tempfile.TemporaryDirectory(dir='private') as temp:
            path=Path(temp)
            tag=f'ootfa-us12-{edition}-link'
            sources=[(base,tag+'-addon.bps')]
            if edition=='field':
                sources.append((clean,tag+'.bps'))
            for source,name in sources:
                src,bps,check=path/'in.z64',path/name,path/'out.z64'
                src.write_bytes(source)
                subprocess.run([args.flips,'--create','--exact','--bps',src,target,bps],check=True)
                subprocess.run([args.flips,'--apply',bps,src,check],check=True)
                data=bps.read_bytes()
                if apply_patch(source,data)!=result or check.read_bytes()!=result:
                    raise ValueError(name)
                r['patches'][name]=dict(source=digest(source),sha256=digest(data),size=len(data))
                (Path('extras')/name).write_bytes(data)
        reports[edition]=r
    if not args.images_only:
        Path('extras/link.json').write_text(json.dumps(reports,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tree',type=Path)
    p.add_argument('flips',type=Path)
    p.add_argument('--images-only',action='store_true')
    build(p.parse_args())
