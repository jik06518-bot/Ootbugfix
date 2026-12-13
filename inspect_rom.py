"""Read-only preflight for US NTSC Rev 2. Never writes a ROM."""
import hashlib
import struct
import sys
from pathlib import Path

SIZE = 32 * 1024 * 1024
MAGIC = bytes.fromhex("80371240")
NTSC12 = {"2258052847bdd056c8406a9ef6427f13", "57a9719ad547c516342e1a15d5c28c3d"}


def normalize(data):
    if data[:4] == MAGIC:
        return data
    for width in (2, 4):
        if data[:width][::-1] == MAGIC[:width] and len(data) % width == 0:
            out = bytearray(len(data))
            for i in range(width):
                out[i::width] = data[width-1-i::width]
            if out[:4] == MAGIC:
                return bytes(out)
    raise ValueError("Invalid N64 byte order")


def segment(data, index):
    start, end, offset, limit = struct.unpack_from(">4I", data, 0x7960 + index * 16)
    stop = limit or offset + end - start
    if end <= start or not offset < stop <= len(data):
        raise ValueError(f"Bad DMA entry {index}")
    if limit and data[offset:offset+4] != b"Yaz0":
        raise ValueError(f"Expected Yaz0 in DMA entry {index}")
    return hex(start), hex(end), hex(offset), hex(stop)


def inspect(path):
    if path.stat().st_size != SIZE:
        raise ValueError("Expected uncompressed ROM file of 32 MiB")
    data = normalize(path.read_bytes())
    digest = hashlib.md5(data).hexdigest()
    print("MD5", digest, "SHA256", hashlib.sha256(data).hexdigest())
    if hashlib.sha256(data).hexdigest() != "49acd3885f13b0730119b78fb970911cc8aba614fe383368015c21565983368d" or data[0x3B:0x40] != b"CZLE\x02" or digest not in NTSC12:
        raise ValueError("Expected clean USA NTSC 1.2")
    for index, name in [(20, "font"), (22, "English"), (27, "code")]:
        print(name, "VROM and physical ranges", *segment(data, index))


if __name__ == "__main__":
    try:
        inspect(Path(sys.argv[1]))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
