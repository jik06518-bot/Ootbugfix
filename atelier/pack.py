"""Create private, switchable USA 1.2 model/texture pages from the supplied patches."""
from pathlib import Path
import argparse
import re
import struct
import subprocess
import tempfile
import zipfile

import crunch64
from .surfaces import enhance, samples, TILES
from extras.link64 import (apply_patch, read_dma_table, unpack, checked, digest, DMA, REVISIONS,
                           DONOR, DONOR_IMAGE, offset, translate, verify_crc6105, fix_crc6105)
from extras.link import transform as detail
from remaster.objects import banks, transform
from remaster.map_ink import labels

NEXT_SHA = 'd1b3e1a1883415b40a9027521e0368d9ce53da2c62d7e23bde42656f64147304'
WORK = Path('private/atelier')
PREVIOUS = 'c4f68bc9e090a8f2c76bb18e62505e5fc12ebb6c21902123d3f9ce1b94e7ac92'
NAME = 'ootfa-us12-atelier'
BASE = 0x2200000
DIRECTORIES = 9
REDUX = '8cd7422732bd817522ab0b7a2e5b296a9e3fe1ea736e81ad3c338d2e7f4f848a'
REDUX_IMAGE = 'fd21c9404f8b9c722986788b867dd8ee2af68ae32c17ddd1598de176938c0802'


def profile(number, blocks, edits):
    if len(blocks)>32 or len(edits)>192:
        raise ValueError('Too many entries')
    records=b''.join(struct.pack('>III',*row) for row in blocks+edits).ljust(4080,b'\0')
    check=0
    for word, in struct.iter_unpack('>I',records):
        check=(check*33+word)&0xffffffff
    return struct.pack('>4I',0x41543100+number,len(blocks),len(edits),check)+records


def graphics_words(before, after, target, address, mm):
    # Refuse mismatching opcodes, data layout and unrelated Redux edits.
    rows=[]
    for pos in range(0x69110,0xe6b78,4):
        if not (pos<=0x6a810 or 0xe65a0<=pos<=0xe696c or 0xe6a38<=pos<=0xe6b74): continue
        a,b=(struct.unpack_from('>I',data,pos)[0] for data in (before,after))
        if a==b: continue
        where=offset(27,pos,True,address('gPlayerLeftHandBgsDLs')-0x800fcc48,
                     address('Player_DrawImpl')-0x8007b1f8)
        old=struct.unpack_from('>I',target,where)[0]
        if pos<0x80000:
            if a>>26 not in (9,15) or (a^b)&0xffff0000 or (a^old)&0xfc00ffff:
                raise ValueError(f'Different instruction {pos:x}')
            new=(old&0xffff0000)|(b&65535)
        else:
            if old!=a: raise ValueError(f'Player data moved at {pos:x}')
            # Exclude Redux melee length, keep stock collisions and reach.
            if mm and pos==0xe6b18: continue
            if not (0xe6a38<=pos<=0xe6a40 or (a>>24==6 and (not b or b>>24==6))):
                raise ValueError(f'Unexpected data reference {pos:x}')
            new=b
        rows.append((address('_codeSegmentStart')+where,old,new))
    if len(rows)!=(123 if mm else 169): raise ValueError(len(rows))
    return rows


def donor_profiles(us10, read, address):
    table=read_dma_table(us10,0x7430)
    patch=checked(Path('private/inbox/Oot3dLink64.bps').read_bytes(),DONOR,'OOT3D')
    with zipfile.ZipFile(Path('private/inbox/next/[5138]Ocarina of Time Redux.zip')) as archive:
        redux=checked(archive.read('Ocarina of Time Redux.bps'),REDUX,'Redux')
    for mm,bps,sha in [(False,patch,DONOR_IMAGE),(True,redux,REDUX_IMAGE)]:
        image=checked(apply_patch(us10,bps),sha,'model source')
        ot=read_dma_table(image,0x7430)
        def pair(i):
            return unpack(us10,table[i]),unpack(image,ot[i])
        edits=graphics_words(*pair(27),read(27),address,mm)
        blocks={i:pair(i)[1] for i in (502,503)}
        for i in (120,238,401):
            a,b=pair(i)
            if a==b: continue
            if i==401 and mm:
                if a[:0x32c]!=b[:0x32c] or a[0x330:]!=b[0x330:] or read(i)[0x32c:0x330]!=a[0x32c:0x330]:
                    raise ValueError('Unexpected display list')
                blocks[i]=read(i)[:0x32c]+b[0x32c:0x330]+read(i)[0x330:]
            else:
                blocks[i]=translate(i,a,b,read(i),True)
        if not mm:
            a,b=pair(34)
            # Locate the full unique table in the rebuilt player rather than reusing a v1.0 address.
            old=a[0x2253c:0x2255c]
            new=b[0x2253c:0x2255c]
            if read(34).count(old)!=1 or a.replace(old,new)!=b: raise ValueError('Boot display lists')
            blocks[34]=read(34).replace(old,new)
        yield blocks,edits


EXTRA_SHA = '58bc587f3450f60cbd138d1e2003310fe04446d34e5f112e8b5e3998f1da73a5'


HUB_SHA = 'b3c884b153c23578091c5d116224aed119ea8035083d24451322f4b64eb9efd9'


def build(polish=False, extra=False, hub=False, journey=False, classic=False):
    journey = journey or classic
    hub = hub or journey
    extra = extra or hub
    polish = polish or extra
    work=Path('private/polish') if polish else WORK
    name='ootfa-us12-polish' if polish else NAME
    if extra:
        from title.pack import POLISH, install
        variant='classic' if classic else 'next' if journey else 'hub' if hub else 'extra'
        work=Path('private')/variant
        name='ootfa-us12-'+variant
    raw=(work/'private/ootfa-us12-plus.z64').read_bytes()
    clean=checked(Path('private/us12.z64').read_bytes(),REVISIONS['12'][1],'US12')
    us10=checked(Path('private/us10.z64').read_bytes(),REVISIONS['10'][1],'US10')
    if classic:
        prior=checked(Path('private/next/ootfa-us12-next.z64').read_bytes(),NEXT_SHA,'Next')
    elif journey:
        prior=checked(Path('private/hub/ootfa-us12-hub.z64').read_bytes(),HUB_SHA,'Hub')
    elif hub:
        prior=checked(Path('private/extra/ootfa-us12-extra.z64').read_bytes(),EXTRA_SHA,'Extra')
    elif extra:
        prior=checked(Path('private/polish/ootfa-us12-polish.z64').read_bytes(),POLISH,'Polish')
    elif polish:
        prior=checked((WORK/(NAME+'.z64')).read_bytes(),
                      '703712b2a42b17e848ed7896e47bf98cbefaf46224137fc2942658609f505a7b','atelier')
    else:
        prior=checked(Path('private/refine/ootfa-us12-oot3d-refine.z64').read_bytes(),PREVIOUS,'refine')
    tree=work/'tree'
    linker=(work/'game.map').read_text()
    def address(name): return int(re.search(r'0x([0-9a-f]+) +'+name+r'\b',linker)[1],16)
    if address('_codeSegmentStart')!=0x800116e0 or len(raw)>BASE or not verify_crc6105(raw):
        raise ValueError('Unexpected ROM or placement')
    table=read_dma_table(raw,DMA)
    def read(i): return unpack(raw,table[i])
    game=bytearray(raw)
    tile=table[16]
    # Compiling the additional world-map markers changes the allocated MIPS register.
    # Require the full RGB command, including the low byte, in the new overlay.
    ink='3c0ffa003c015a2c24590008ae1902c0ac4f0000952e020834211100' if journey else '3c0efa003c015a2c'
    if tile.is_compressed or bytes.fromhex(ink) not in read(33):
        raise ValueError('Map ink')
    game[tile.rom_start:tile.rom_start+tile.size]=labels(read(16),True)
    previous=read_dma_table(prior,DMA)
    for i in (11,12,14,15,16,17,20,22,805,939,940,*range(880,937)):
        if hub and i==805:  # checked after the title is installed below
            continue
        if unpack(game,table[i])!=unpack(prior,previous[i]): raise ValueError(f'Localized segment {i}')
    all_objects={i:transform(i,read(i),tree,True)[0] for i in banks(True)}
    remaster={i:all_objects.pop(i) for i in (502,503)}
    refined={i:detail(data,tree,i)[0] for i,data in remaster.items()}
    all_objects[498]=detail(all_objects[498],tree,498)[0]
    fields=samples(work)
    vanilla=read_dma_table(clean,DMA)
    landscape={i:enhance(i,read(i),unpack(clean,vanilla[i]),fields) for i in TILES}
    models=[({},[]),(remaster,[]),(refined,[]),*donor_profiles(us10,read,address)]
    if classic:
        from classic.fit import fit
        child_bank = models[3][0]
        child_bank[503] = fit(child_bank[503])
    groups=[models,[({},[]),(all_objects,[])],[({},[]),(landscape,[])]]
    game.extend(bytes(BASE+DIRECTORIES*4096-len(game)))
    index=0
    for group in groups:
        ids=sorted(set().union(*(p.keys() for p,_ in group)))
        for updates,edits in group:
            directory=[]
            for i in ids:
                entry=table[i]
                if not entry.is_compressed: raise ValueError(i)
                begin,stop=entry.rom_start,entry.rom_end
                if i in updates:
                    data=updates[i]
                    if len(data)!=entry.size or data==read(i): raise ValueError(f'Size or identical asset {i}')
                    payload=bytes(crunch64.yaz0.compress(data))
                    if bytes(crunch64.yaz0.decompress(payload))!=data: raise ValueError('Yaz0 mismatch')
                    begin=len(game)
                    game.extend(payload)
                    game.extend(bytes(-len(game)%16))
                    stop=len(game)
                directory.append((i,begin,stop))
            loc=BASE+index*4096
            game[loc:loc+4096]=profile(index,directory,edits)
            print(index,len(updates),len(edits),hex(len(game)),flush=True)
            index+=1
    assert index==DIRECTORIES and len(game)<=0x2800000
    game.extend(bytes(-len(game)%0x100000))
    result=fix_crc6105(bytes(game))
    if not verify_crc6105(result) or read_dma_table(result,DMA)!=table:
        raise ValueError('CRC or native DMA layout')
    if extra:
        result=install(result,clean)
        if hub and unpack(result,read_dma_table(result,DMA)[805])!=unpack(prior,previous[805]):
            raise ValueError('Title logo differs from Extra')
    elif polish:
        from polish.check import check_banks
        check_banks(result)
    target=work/(name+'.z64')
    target.write_bytes(result)
    print('Game',digest(result),len(result),flush=True)
    return target,clean,None if classic else prior


def patches(flips,target,clean,prior):
    result=target.read_bytes()
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        src,rebuilt=Path(temp)/'source.z64',Path(temp)/'check.z64'
        sources = [(clean, '')]
        if prior is not None:
            sources.append((prior, '-addon'))
        for data,suffix in sources:
            bps=Path(temp)/(target.stem+suffix+'.bps')
            src.write_bytes(data)
            subprocess.run([flips,'--create','--exact','--bps',src,target,bps],check=True)
            subprocess.run([flips,'--apply',bps,src,rebuilt],check=True)
            if rebuilt.read_bytes()!=result or apply_patch(data,bps.read_bytes())!=result: raise ValueError(bps)
            print(bps.name,digest(bps.read_bytes()))
            bps.replace(target.parent/bps.name)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--flips',type=Path)
    ap.add_argument('--polish',action='store_true')
    ap.add_argument('--extra',action='store_true')
    ap.add_argument('--hub',action='store_true')
    ap.add_argument('--next',action='store_true',dest='journey')
    ap.add_argument('--classic',action='store_true')
    args=ap.parse_args()
    outputs=build(args.polish, args.extra, args.hub, args.journey, args.classic)
    if args.flips: patches(args.flips,*outputs)
