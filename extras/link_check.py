"""Reconstruct the vertices consumed by each draw command, including our F3DEX2 calls."""
from collections import Counter
import struct
from .curves import LIMBS,REGIONS,triangles,each_edge


def stream(obj, entry, start, end):
    stack=[]
    pc=entry
    cache={}
    matrix=0
    for _ in range(4096):
        w,p=struct.unpack_from('>II',obj,pc)
        pc+=8
        op=w>>24
        if op==0xdf:
            if not stack:
                return
            pc=stack.pop()
        elif op==0xde and p>>24==6:
            target=p&0xffffff
            if w!=0xde000000 or target%8 or not start<=target<end or stack:
                raise ValueError('Unsafe sublist call')
            stack.append(pc)
            pc=target
        elif op==1:
            count=(w>>12)&255
            first=((w>>1)&127)-count
            off=p&0xffffff
            if first<0 or count<1 or first+count>32 or off%8 or p>>24!=6 or off+16*count>len(obj):
                raise ValueError('Bad cache update')
            if stack and not start<=off<off+16*count<=end:
                raise ValueError('Added vertex outside reserved area')
            for i in range(count):
                cache[first+i]=(matrix,off+i*16)
        elif op in (5,6):
            for face in triangles(w,p):
                yield tuple(cache[k] for k in face)
        else:
            if op==0xda:
                matrix=p
            yield w,p
    raise ValueError('Unterminated sublist')


def check_geometry(before,after,tags,prefix,report):
    lo,hi,_=REGIONS[prefix]
    for part in LIMBS:
        pc=int(tags[prefix+part+'DL']['Offset'],16)
        old=list(stream(before,pc,lo,hi))
        new=list(stream(after,pc,lo,hi))
        def states(events):
            return [e for e in events if len(e)==2]
        if states(old)!=states(new):
            raise ValueError(f'Changed material or matrix in {part}')
        # A triangle may stay intact or split into two with a common midpoint.
        # Each midpoint must be shared by two source triangles in opposite order.
        idx=0
        midpoints=Counter()
        for event in old:
            if new[idx]==event:
                idx+=1
                continue
            if len(event)!=3:
                raise ValueError('Draw sequence mismatch')
            first,second=new[idx:idx+2]
            for a,b,c in each_edge(event):
                mid=first[1]
                if first==(a,mid,c) and second==(mid,b,c):
                    if not lo<=mid[1]<hi or mid[0]!=a[0] or a[0]!=b[0] or b[0]!=c[0]:
                        raise ValueError('Invalid split matrix')
                    midpoints[(a,b,mid)]+=1
                    break
            else:
                raise ValueError('Changed original winding or cache')
            idx+=2
        if idx!=len(new) or len(new)-len(old)!=2*report['new_vertices'].get(part,0):
            raise ValueError(f'Face count mismatch in {part}')
        for (a,b,m),n in midpoints.items():
            if n!=1 or midpoints[(b,a,m)]!=1:
                raise ValueError('Split edge missing its other half')
