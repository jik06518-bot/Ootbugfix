"""Read patch records without extracting models or applying foreign patches."""
import argparse
import hashlib
from pathlib import Path
import struct
import zlib

from ootfa.bps import _Reader
from ootfa.rom import read_dma_table


def records(data):
    if data.startswith(b'PPF30'):
        if data[56] != 0:
            raise ValueError('Expected a binary PPF image')
        pos = 60 + (1024 if data[57] else 0)
        while pos < len(data):
            if data[pos:pos+12] == b'@BEGIN_FILE_':
                break
            address, length = struct.unpack_from('<QB', data, pos)
            pos += 9 + length * (1 + data[58])
            if not length or pos > len(data):
                raise ValueError('Broken PPF record')
            yield address, length
        return
    if not data.startswith(b'BPS1') or zlib.crc32(data[:-4]) != int.from_bytes(data[-4:], 'little'):
        raise ValueError('Expected a valid BPS1 patch')
    stream = _Reader(data, len(data) - 12)
    source, target = stream.number(), stream.number()
    stream.read(stream.number())
    print('BPS sizes', source, target, 'source CRC', data[-12:-8][::-1].hex())
    pos = 0
    while stream.position < stream.end:
        action = stream.number()
        length, kind = (action >> 2) + 1, action & 3
        if kind == 1:
            stream.read(length)
        elif kind > 1:
            stream.number()
        if kind:
            yield pos, length
        pos += length
    if pos != target:
        raise ValueError('Unexpected target length')


def inspect(file, rom):
    data = file.read_bytes()
    # Physical intervals are candidates for conflict, not a byte diff.
    # Redux PPF records target a decompressed image, so also show VROM.
    ppf = data.startswith(b'PPF30')
    dma = read_dma_table(rom, 0x7430)
    zones = {}
    for i, label in [(2,'dma'), (7,'animation'), (20,'font'), (22,'dialogue'), (27,'code'),
                     (498,'shared'), (502,'adult'), (503,'child'), (518,'horse')]:
        e = dma[i]
        zones[label] = ((e.vrom_start, e.vrom_end) if ppf else
                        (e.rom_start, e.rom_end or e.rom_start + e.size))
    covered = dict.fromkeys(zones, 0)
    count = 0
    for start, n in records(data):
        count += 1
        for k, (a, b) in zones.items():
            covered[k] += max(0, min(start + n, b) - max(a, start))
    print(file.name, hashlib.sha256(data).hexdigest(), count, covered)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('patches', type=Path, nargs='+')
    files = parser.parse_args().patches
    base = Path('private/us10.z64').read_bytes()
    print('Original US 1.0 CRC', hex(zlib.crc32(base)))
    for f in files:
        inspect(f, base)
