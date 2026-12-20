"""Private USA 1.2 Persian start screen. Only title textures change."""
from pathlib import Path
import argparse
import struct
import crunch64
from atelier.pack import (BASE, DMA, REVISIONS, checked, digest, fix_crc6105, patches,
                          read_dma_table, unpack, verify_crc6105)
from polish.check import check_banks
from .assets import title_object, subtitle

WORK = Path('private/title')
POLISH = '44b57d001ed8232838438d53e17654923e84a18e25d496d530bd22cba47e6bc0'
OBJECT = 805
ACTOR = 361


def install(rom, clean):
    """Use the verified gap before Atelier. Leave every existing physical file in place."""
    if not verify_crc6105(rom) or rom[59:64] != b'CZLE\x02':
        raise ValueError('USA 1.2 header or CRC')
    table = read_dma_table(rom, DMA)
    original = unpack(clean, read_dma_table(clean, DMA)[OBJECT])
    updates = {
        ACTOR: subtitle(unpack(rom,table[ACTOR]),WORK),
        OBJECT: title_object(unpack(rom,table[OBJECT]), original, WORK),
    }
    start = BASE - 0x20000
    end = max((f.rom_end or f.rom_start + f.size) for f in table if f.rom_start != 0xffffffff)
    out = bytearray(rom)
    changed = [(16,24)]
    for index, data in updates.items():
        payload = bytes(crunch64.yaz0.compress(data))
        stop = start + ((len(payload) + 15) & ~15)
        if stop > BASE or start < end or any(rom[start:stop]) or len(data)!=table[index].size:
            raise ValueError('No verified space for title data')
        out[start:start+len(payload)] = payload
        descriptor = DMA + 16 * index + 8
        struct.pack_into('>II', out, descriptor, start, stop)
        changed.extend([(descriptor,descriptor+8), (start,stop)])
        start = stop
    result = fix_crc6105(bytes(out))
    actual = read_dma_table(result, DMA)
    if {i for i in range(len(table)) if table[i]!=actual[i]}!=set(updates):
        raise ValueError('Unexpected DMA changes')
    for index, data in updates.items():
        if unpack(result,actual[index])!=data:
            raise ValueError('Title readback')
    restored = bytearray(result)
    for a,b in changed:
        restored[a:b] = rom[a:b]
    if restored != rom:
        raise ValueError('Unexpected changes outside the title')
    check_banks(result)
    return result


def build(flips=None):
    prior = checked(Path('private/polish/ootfa-us12-polish.z64').read_bytes(), POLISH, 'Polish')
    clean = checked(Path('private/us12.z64').read_bytes(), REVISIONS['12'][1], 'USA 1.2')
    result = install(prior, clean)
    target = WORK/'ootfa-us12-title.z64'
    target.write_bytes(result)
    print('Title', digest(result), flush=True)
    if flips:
        patches(flips, target, clean, prior)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--flips', type=Path)
    build(parser.parse_args().flips)
