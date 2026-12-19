"""Conservative offline refinement of closed, lit patches of a rigid N64 mesh."""
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
import struct


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def minus(a, b):
    return tuple(x-y for x, y in zip(a, b))


def unit(v):
    size = sqrt(dot(v, v))
    return tuple(x/size for x in v) if size else (0, 0, 0)


def area(p, q, r):
    a, b, c = minus(q, p)
    d, e, f = minus(r, p)
    return b*f-c*e, c*d-a*f, a*e-b*d


def faces(data, start, lo, hi):
    """Decode F3DEX2 cache indices for one limb. Keep matrix seams separate."""
    cache, matrix = {}, 0
    for at in range(start, len(data)-7, 8):
        a, b = struct.unpack_from('>II', data, at)
        op = a >> 24
        if op == 0xDF:
            return
        if op == 0xDA:
            matrix = b
        if op == 1:
            count = (a >> 12) & 255
            end = (a >> 1) & 127
            addr = b & 0xFFFFFF
            if (b >> 24 != 6 or not 0 < count <= end <= 32 or addr < lo or
                    (addr-lo) % 16 or addr+16*count > hi):
                raise ValueError(f'Unexpected vertex load at {at:#x}')
            cache.update({end-count+i: (matrix, addr+16*i) for i in range(count)})
        if op in (5, 6):
            for word in ((a,) if op == 5 else (a,b)):
                yield tuple(cache[(word >> s) & 127] for s in (17,9,1))
        if op in (2, 4, 7) or (op == 0xDE and a & 0x10000):
            raise ValueError('Unsupported geometry command')
    raise ValueError('Unterminated display list')


def refine(data, tags, name):
    """Relax the interior while retaining the original rim, sharp edges and UVs."""
    block = tags[name+'Vtx']
    lo = int(block['Offset'], 16)
    hi = lo + int(block['Count'])*16
    tris = list(faces(data, int(tags[name+'DL']['Offset'], 16), lo, hi))
    ids = {v for tri in tris for v in tri}
    if len({a for _, a in ids}) != len(ids):
        raise ValueError(f"Vertex used with multiple matrices in {name}")
    grouped, edges, around, pinned = defaultdict(set), Counter(), defaultdict(set), set()
    for matrix, addr in ids:
        grouped[matrix, struct.unpack_from('>hhh', data, addr)].add(addr)
    key = {(m, addr): (m, p) for (m, p), group in grouped.items() for addr in group}
    normal = {a: struct.unpack_from('bbb', data, a+12) for _, a in ids}
    mesh = []
    for tri in tris:
        t = tuple(key[v] for v in tri)
        if len(set(t)) < 3 or len({v[0] for v in t}) != 1:
            pinned.update(t)
            continue
        mesh.append(t)
        for u, v in combinations(t, 2):
            edges[tuple(sorted((u, v)))] += 1
            around[u].add(v)
            around[v].add(u)
    for edge, count in edges.items():
        if count != 2:
            pinned.update(edge)
    # Duplicate positions may encode a deliberately hard edge or a UV split.
    # Only smooth compatible normals, and move all copies by exactly the same amount.
    points, lights = {}, {}
    for v, group in grouped.items():
        normals = [unit(normal[a]) for a in sorted(group)]
        if (v in pinned or len(around[v]) < 3 or any(dot(n, n) < .99 for n in normals)
                or any(dot(a,b) < .75 for a,b in combinations(normals,2))):
            continue
        n = unit(tuple(map(sum,zip(*normals))))
        neighbors = sorted(around[v])
        delta = [minus(k[1],v[1]) for k in neighbors]
        radius = min(sqrt(dot(d,d)) for d in delta)
        if radius < 20:
            continue
        # A small tangential correction avoids shrinkage of curved surfaces.
        mean = tuple(x/len(delta) for x in map(sum,zip(*delta)))
        shift = tuple(x - .82*dot(mean,n)*y for x,y in zip(mean,n))
        limit = min(9, radius*.055)
        gain = min(.085, limit/max(1,sqrt(dot(shift,shift))))
        points[v] = tuple(x + round(y*gain) for x,y in zip(v[1],shift))
        near = [unit(normal[a]) for k in neighbors for a in sorted(grouped[k])
                if dot(unit(normal[a]), n) > .70]
        if near:
            avg = unit(tuple(map(sum,zip(*near))))
            for addr in group:
                old = normal[addr]
                if 117 <= sqrt(dot(old,old)) <= 131:
                    new = unit(tuple(.74*x + .26*y for x,y in zip(unit(old),avg)))
                    lights[addr] = tuple(round(126*z) for z in new)
    # Reject any local change that collapses, stretches or reverses a face.
    for _ in range(len(points)+1):
        reject = set()
        for t in mesh:
            old = area(*(v[1] for v in t))
            new = area(*(points.get(v,v[1]) for v in t))
            if old != new and (not .81*dot(old,old) <= dot(new,new) <= 1.21*dot(old,old)
                               or dot(unit(old),unit(new)) < .995):
                reject.update(v for v in t if v in points)
        if not reject:
            break
        for v in reject:
            del points[v]
    moved = 0
    for v, pos in points.items():
        if v[1] != pos:
            for a in grouped[v]:
                struct.pack_into('>hhh',data,a,*pos)
                moved += 1
    for a, n in lights.items():
        struct.pack_into('bbb',data,a+12,*n)
    return len(tris), moved, sum(normal[a]!=n for a,n in lights.items())
