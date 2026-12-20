"""Verify that the menus do not alter any item, scene, room or bank in Next."""
from pathlib import Path
import struct

import crunch64

from atelier.pack import BASE, DIRECTORIES, DMA, NEXT_SHA, checked, read_dma_table, verify_crc6105


def content(rom, entry):
    if entry.is_syms:
        return b''
    if entry.is_compressed:
        data = crunch64.yaz0.decompress(rom[entry.rom_start:entry.rom_end])
    else:
        data = rom[entry.rom_start:entry.rom_start+entry.size]
    if len(data)!=entry.size:
        raise ValueError('Truncated DMA member')
    return data


def room_links(before, after, addresses):
    """Only a new start/end pair for the *same* DMA entry may change."""
    if len(before)!=len(after):
        raise ValueError('Scene size changed')
    pos = links = 0
    starts, pairs = addresses
    for offset,(word,) in enumerate(struct.iter_unpack('>I',before)):
        if word not in starts:
            continue
        start = offset*4
        prior = before[start:start+8]
        if start<pos or prior not in pairs:
            continue
        if before[pos:start]!=after[pos:start]:
            raise ValueError(f'Unexpected content before {start:#x}')
        pos=start+8
        if pairs[prior]!=after[start:pos]:
            raise ValueError(f'Incorrect DMA reference at {start:#x}')
        links+=1
    if before[pos:]!=after[pos:]:
        raise ValueError(f'Unexpected content after {pos:#x}')
    return links


def verify(old, new):
    prior = checked(old, NEXT_SHA, 'Next')
    if not verify_crc6105(new):
        raise ValueError('Bad cartridge checksum')
    a,b = [read_dma_table(r,DMA) for r in (prior,new)]
    if len(a)!=len(b) or len(b)!=1510:
        raise ValueError('Unexpected DMA count')

    def pair(entry):
        return struct.pack('>II',entry.vrom_start,entry.vrom_end)

    # Locate *all* original pairs, even in an otherwise unchanged scene: a
    # missed relocation would compare byte-for-byte equal but still be wrong.
    moved = {pair(x):pair(y) for x,y in zip(a[944:],b[944:])
             if not x.is_syms and pair(x)!=pair(y)}
    if not moved:
        raise ValueError('Expected shifted scene VROM ranges for Classic')
    addresses = ({int.from_bytes(k[:4],'big') for k in moved},moved)
    links = 0
    for idx,(x,y) in enumerate(zip(a,b)):
        if 27<=idx<498 or idx in (0,2):
            if idx not in (32,33) and x.size!=y.size:
                raise ValueError(f'Unexpected overlay size at {idx}')
            continue
        before,after=content(prior,x),content(new,y)
        if idx<944:
            if before!=after:
                raise ValueError(f'Asset {idx} changed')
            continue
        try:
            links+=room_links(before,after,addresses)
        except ValueError as e:
            raise ValueError(f'DMA {idx}: {e}') from e

    # Some alternate profiles replace actor overlays, whose linked addresses
    # move with the menus. Compare the actual edits against each build's base.
    def profile(rom, table, index):
        pos=BASE+index*4096
        tag,count,words,_=struct.unpack_from('>4I',rom,pos)
        if tag!=0x41543100+index or count>32 or words>192:
            raise ValueError('Invalid profile header')
        pos+=16
        files={}
        for slot,begin,end in struct.iter_unpack('>3I',rom[pos:pos+12*count]):
            raw=crunch64.yaz0.decompress(rom[begin:end])
            if slot<498 or slot>=944:
                base=content(rom,table[slot])
                if len(raw)!=len(base):
                    raise ValueError('Alternate segment size changed')
                files[slot]=[(i,x,y) for i,(x,y) in enumerate(zip(base,raw)) if x!=y]
            else:
                files[slot]=raw
        pos+=12*count
        return files,rom[pos:pos+12*words]

    for index in range(DIRECTORIES):
        if profile(prior,a,index)!=profile(new,b,index):
            raise ValueError(f'Profile {index} changed')
    print(f'Preserved non-code assets and alternate banks. Verified {links} relocated scene references.')


if __name__=='__main__':
    verify(Path('private/next/ootfa-us12-next.z64').read_bytes(),
           Path('private/classic/ootfa-us12-classic.z64').read_bytes())
