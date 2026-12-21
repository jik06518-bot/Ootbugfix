"""Fit the rigid masks in the supplied Link64 child bank, without runtime work."""
import hashlib
import struct

CHILD = '96e523ea0405b64333a7e7194367edca224986ba378d80e27679071992540cd4'
# Addresses in the *relocated* 3DS mask table, not the N64 object.
# Exclude the bunny hood, which uses two additional animated ear matrices.
RIGID = {0x29130:59, 0x293B0:69, 0x292C0:28, 0x28DA0:54,
         0x28B98:50, 0x288F8:132, 0x28FD0:42}


def vertices(data, start):
    result = set()
    for pos in range(start, len(data)-7, 8):
        cmd, arg = struct.unpack_from('>II', data, pos)
        op = cmd >> 24
        if op == 0xDF:
            return result
        if op == 0xDE or (op == 0xDA and arg != 0x0D0001C0):
            raise ValueError('Unexpected mask branch or joint')
        if op != 1:
            continue
        count = (cmd >> 12) & 255
        first = arg & 0xFFFFFF
        end = first + 16*count
        if arg >> 24 != 6 or not 1<=count<=32 or first%16 or not 0x1D0E0<=first<end<=0x25700:
            raise ValueError('Unexpected mask vertex range')
        result.update(range(first, end, 16))
    raise ValueError('Missing mask terminator')


def grow(v):
    # Round symmetrically so mirrored seams stay coincident.
    return v + (1 if v>=0 else -1)*((abs(v)+12)//25)


def fit(data):
    if hashlib.sha256(data).hexdigest() != CHILD:
        raise ValueError('Expected the original Link64 child bank')
    out = bytearray(data)
    used = set()
    for start, count in RIGID.items():
        points = vertices(data, start)
        if len(points)!=count or not points.isdisjoint(used):
            raise ValueError('Unexpected or shared mask vertices')
        used.update(points)
        for pos in points:
            x,y,z = struct.unpack_from('>hhh', data, pos)
            # Head-local X is forward. The new fringe is 149 units shallower,
            # 115 units lower at the crown and wider at the temples. Close
            # only part of the gap. A uniform 4% scale preserves normals.
            xyz = 952+grow(x-1024), -510+grow(y+550), grow(z)
            struct.pack_into('>hhh', out, pos, *xyz)
    return bytes(out)
