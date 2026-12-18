"""Private 32 KiB SRAM fixtures. The caller handles Mupen word order."""
import struct

START, STRIDE, LENGTH = 0x20, 0x1450, 0x1354


def slot(buf, n):
    start = START + STRIDE * n
    return memoryview(buf)[start:start + LENGTH]


def checksum(data):
    return sum(struct.unpack('>2473H', data[:-2])) & 65535


def damage_copies(buf):
    # Three distinguishable, valid backups, plus three corrupt primary files.
    # Fill unused bytes so checking a rewrite never relies on adjacent RAM values.
    template = bytes(slot(buf, 0))
    for n in range(6):
        data = slot(buf, n)
        data[:] = template
        struct.pack_into('>H', data, 0x22, 10 + n % 3)  # deaths
        struct.pack_into('>H', data, LENGTH - 2, checksum(data))
        if n < 3:
            data[0x30] ^= 1
        end = START + STRIDE * (n + 1)
        buf[end - (STRIDE - LENGTH):end] = bytes([0xA0 + n]) * (STRIDE - LENGTH)


def verify_slots(before, after, saved):
    expected = bytearray(before)
    for n in range(3):
        data = slot(after, n)
        assert checksum(data) == int.from_bytes(data[-2:], 'big'), ('invalid checksum', n)
        assert data == slot(after, n + 3), ('backup mismatch', n)
        if saved and n == 0:
            assert data[0x70] >> 4 == 2  # Iron Boots equipped via D-left
            assert data[0x1C:0x24] == slot(before, 3)[0x1C:0x24]
            slot(expected, 3)[:] = data
        slot(expected, n)[:] = slot(expected, n + 3)
    assert after == expected, 'Unexpected change to SRAM header, other files or slot padding'
