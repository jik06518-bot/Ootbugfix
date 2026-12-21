"""Verify that the menus do not alter any item, scene, room or bank in Next."""
from pathlib import Path
import struct
import hashlib

import crunch64

from .fit import fit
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


def linked_boot(before):
    # Next is pinned by SHA. Reconstruct its exact boot image after linking
    # Classic 2: code grows by 0x180, BSS alignment absorbs 0x10 at its end.
    # Only these low halves change. Compare every opcode and all other bytes.
    expected = bytearray(before)
    for off in (0x168, 0x1A8, 0x1AC, 0x72C, 0x734, 0xA78, 0x1074, 0x108C, 0x1250, 0x126C):
        lo, = struct.unpack_from('>H', before, off+2)
        struct.pack_into('>H', expected, off+2, lo + (0x170 if off == 0x1AC else 0x180))
    return expected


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
    # Pinned US 1.2 linker and Next baseline. Only the journal code, file
    # select, pause and shop may change length. Check the expected deltas.
    growth = {27:384, 32:-416, 33:39392, 78:1040}
    # These rooms use gIdentityMtx directly. Reconstruct the full G_MTX
    # commands from both link maps, preserving the geometry and texture bytes.
    matrices = {1205:8, 1211:17, 1212:17, 1213:17, 1214:17, 1215:17, 1331:8}
    old_mtx = bytes.fromhex('DA380003 80108AA0')
    new_mtx = bytes.fromhex('DA380003 80108C20')
    links = 0
    for idx,(x,y) in enumerate(zip(a,b)):
        if 27<=idx<498 or idx in (0,2):
            if y.size-x.size != growth.get(idx,0):
                raise ValueError(f'Unexpected overlay size at {idx}')
            continue
        before,after=content(prior,x),content(new,y)
        if idx==1:
            before=linked_boot(before)
        if idx<944:
            if before!=after:
                raise ValueError(f'Asset {idx} changed')
            continue
        if idx in matrices:
            if before.count(old_mtx)!=matrices[idx]:
                raise ValueError(f'Unexpected matrix references in room {idx}')
            before = before.replace(old_mtx, new_mtx)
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
            if rom is prior and index==3 and slot==503:
                raw = fit(raw)
                if hashlib.sha256(raw).hexdigest() != '24b8af7f6bc68f1c918c365a705b099087e4c79c788c70d2941e986b026d0bf7':
                    raise ValueError('Unexpected child mask fit')
            if slot<498 or slot>=944:
                base=content(rom,table[slot])
                if len(raw)!=len(base):
                    raise ValueError('Alternate segment size changed')
                files[slot]=[(i,x,y) for i,(x,y) in enumerate(zip(base,raw)) if x!=y]
            else:
                files[slot]=raw
        pos+=12*count
        edits = rom[pos:pos+12*words]
        if rom is prior and index in (3,4):
            # Only target addresses in the equipment data tables move. MIPS
            # targets in the earlier text segment and both operand words stay put.
            edits = b''.join(struct.pack('>III', addr + (0x180 if 0x801011B0<=addr<=0x80101798 else 0),
                                         original, replacement)
                             for addr,original,replacement in struct.iter_unpack('>III', edits))
        return files,edits

    for index in range(DIRECTORIES):
        if profile(prior,a,index)!=profile(new,b,index):
            raise ValueError(f'Profile {index} changed')
    print(f'Matched assets and banks with the expected 3DS mask edits. Verified {links} relocated scene references.')


if __name__=='__main__':
    verify(Path('private/next/ootfa-us12-next.z64').read_bytes(),
           Path('private/classic/ootfa-us12-classic.z64').read_bytes())
