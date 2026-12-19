"""Small curved patches for the native player objects. F3DEX2, no runtime allocation."""
from collections import defaultdict, Counter
from itertools import groupby
from math import dist, hypot
import struct
from remaster.geometry import area, dot, minus, unit

VERTEX = struct.Struct('>hhhHhhbbbB')
REGIONS = {
    'gLinkChild': (0x5700, 0x5C00, 'UnusedTLUT Unused1Tex Unused2Tex'),
    'gLinkAdult': (0x8380, 0x9380, 'UnusedSheathTex UnusedSheathBandTex UnusedSwordPommelTex '
                    'UnusedSwordGuardTex UnusedSwordEmblemTex'),
}
# Prioritize silhouette over thin parts, weapons and articulated joints.
LIMBS = ('HeadNear','HatNear','TorsoNear','WaistNear','LeftShoulderNear','RightShoulderNear',
         'LeftHandNear','RightHandNear','LeftThighNear','RightThighNear','LeftFootNear','RightFootNear')


def reserve(data, tags, prefix):
    start, stop, names = REGIONS[prefix]
    blocks = []
    for name in names.split():
        t = tags[prefix+name]
        size = int(t['Width'])*int(t['Height'])*{'ci8':1,'rgba16':2}[t['Format']]
        blocks.append((int(t['Offset'],16), size))
    cursor = start
    for at, size in sorted(blocks):
        if at != cursor:
            raise ValueError('Non-contiguous unused material')
        cursor += size
    if cursor != stop or stop > len(data):
        raise ValueError('Invalid unused material bounds')
    for addr, in struct.iter_unpack('>I',data):
        if start+0x06000000 <= addr < stop+0x06000000:
            raise ValueError('Object already references reserved space')
    return start, stop


def midpoint(a,b):
    # Approximate a quadratic edge using the two tangent planes.
    p,q = a[:3],b[:3]
    x,y = a[6:9],b[6:9]
    length = dist(p,q)
    if (length<100 or a[3] or b[3] or a[9]!=b[9] or
            not (115<hypot(*x)<132 and 115<hypot(*y)<132)):
        return None
    n,m = unit(x),unit(y)
    if not .12 < dot(n,m) < .985:
        return None
    l,r = dot(minus(p,q),n),dot(minus(q,p),m)
    if min(l,r) < 0:
        return None
    lift = tuple((l*i+r*j)/8 for i,j in zip(n,m))
    scale = min(1.0, min(32.0,length*.062)/max(hypot(*lift),1))
    pos = tuple(round((i+j)/2+scale*d) for i,j,d in zip(p,q,lift))
    uv = tuple(round((i+j)/2) for i,j in zip(a[4:6],b[4:6]))
    normal = unit(tuple(i+j for i,j in zip(n,m)))
    moved = dist(pos,tuple((i+j)/2 for i,j in zip(p,q)))
    if moved<3:
        return None
    return moved*length, (*pos,0,*uv,*(round(i*126) for i in normal),a[-1])


def each_edge(t):
    for i in range(3):
        yield t[i],t[(i+1)%3],t[(i+2)%3]


def triangles(a,b):
    for word in ((a,b) if a>>24==6 else (a,)):
        if word & 0x00c1c1c1:
            raise ValueError('Invalid F3DEX2 vertex index')
        yield tuple((word >> shift)&31 for shift in (17,9,1))


def groups(data,start,lo,hi):
    """Track matrix, vertex cache contents and live slots for each triangle run."""
    cache, matrix, runs, edges = {},0,[],Counter()
    for addr in range(start,len(data)-7,8):
        a,b = struct.unpack_from('>II',data,addr)
        op = a>>24
        if op==0xdf:
            break
        if op==0xda:
            matrix=b
        if op==1:
            count,end,at=(a>>12)&255,(a>>1)&127,b&0xffffff
            if (b>>24!=6 or not 0<count<=end<=32 or at<lo or at+16*count>hi or (at-lo)%16):
                raise ValueError('Unexpected vertex load')
            for i in range(count):
                cache[end-count+i]=(matrix,at+i*16)
        if op in (2,4,7) or (op==0xde and (a&0x10000 or b!=0x0c000000)):
            raise ValueError('Unsupported graphics or branching command')
        if op not in (5,6):
            continue
        if not runs or runs[-1]['end']!=addr:
            runs.append(dict(start=addr,cache=cache.copy(),matrix=matrix,faces=[]))
        run=runs[-1]
        run['end']=addr+8
        for t in triangles(a,b):
            run['faces'].append(t)
            keys=tuple((cache[k][0], bytes(data[cache[k][1]:cache[k][1]+6])) for k in t)
            for u,v,_ in each_edge(keys):
                edges[tuple(sorted((u,v)))]+=1
    else:
        raise ValueError('Missing display-list end')
    # A slot can be overwritten when no later command uses its current contents.
    live=set()
    for run in reversed(runs):
        live.update(run['cache'][i] for t in run['faces'] for i in t)
        free=[list(g) for available,g in groupby(range(32),lambda i: run['cache'].get(i) not in live) if available]
        run['free']=max(free,key=len,default=[])
    return runs,edges


def candidates(data,run,edges):
    shared=defaultdict(list)
    cache=run['cache']
    verts={i:VERTEX.unpack_from(data,addr) for i,(_,addr) in cache.items()}
    for idx,t in enumerate(run['faces']):
        if any(cache[i][0]!=run['matrix'] for i in t):
            continue
        for u,v,w in each_edge(t):
            shared[tuple(sorted((u,v)))].append((idx,u,v,w))
    result=[]
    for (i,j),pair in shared.items():
        if len(pair)!=2 or pair[0][1:3]!=pair[1][2:0:-1]:
            continue
        keys=tuple(sorted((cache[k][0],bytes(data[cache[k][1]:cache[k][1]+6])) for k in (i,j)))
        if edges[keys]!=2:
            continue
        mid=midpoint(verts[i],verts[j])
        if not mid:
            continue
        score, vertex=mid
        for idx,u,v,w in pair:
            a,b,c=(verts[k][:3] for k in (u,v,w))
            face=area(a,b,c)
            halves=(area(a,vertex[:3],c),area(vertex[:3],b,c))
            if any(dot(unit(face),unit(h))<.96 or not .36*hypot(*face)<hypot(*h)<.64*hypot(*face) for h in halves):
                break
        else:
            result.append((score,vertex,pair))
    return sorted(result,reverse=True)


def packet(faces):
    def indices(t):
        a,b,c=t
        if any(i<0 or i>31 for i in t):
            raise ValueError('Vertex cache overflow')
        return (a<<17)|(b<<9)|(c<<1)
    output=bytearray()
    for i in range(0,len(faces),2):
        second=i+1<len(faces)
        output.extend(struct.pack('>II',((6 if second else 5)<<24)|indices(faces[i]),
                                  indices(faces[i+1]) if second else 0))
    return output


def curve(data,tags,prefix):
    start,stop=reserve(data,tags,prefix)
    ptr=start
    counts={}
    for part in (LIMBS[:4] if prefix=='gLinkChild' else LIMBS):
        key=prefix+part
        vtx=tags[key+'Vtx']
        lo=int(vtx['Offset'],16)
        runs,edges=groups(data,int(tags[key+'DL']['Offset'],16),lo,lo+16*int(vtx['Count']))
        for run in runs:
            if not run['free'] or stop-ptr<48:
                continue
            used,changed,new=set(),{},bytearray()
            for _,vertex,pair in candidates(data,run,edges):
                if any(idx in used for idx,*_ in pair):
                    continue
                count=len(new)//16
                if count>=min(7,len(run['free'])) or ptr+24*(count+2)>stop:
                    break
                slot=run['free'][count]
                new.extend(VERTEX.pack(*vertex))
                for idx,u,v,w in pair:
                    used.add(idx)
                    changed[idx]=[(u,slot,w),(slot,v,w)]
            if not new:
                continue
            faces=[f for idx,t in enumerate(run['faces']) for f in changed.get(idx,[t])]
            count=len(new)//16
            packed=packet(faces)
            oldlen=run['end']-run['start']
            if not oldlen <= len(packed) <= oldlen+8*count:
                raise ValueError((key,oldlen,count,len(faces),len(packed),run['start']))
            # Replace just the first command with a returning sub-list. Retain the
            # original inline footprint and return before the next material.
            dl=ptr+len(new)
            take=len(packed)-oldlen+8
            load=0x01000000|(count<<12)|((run['free'][0]+count)<<1)
            block=new+struct.pack('>II',load,0x06000000+ptr)+packed[:take]+struct.pack('>II',0xdf000000,0)
            if ptr+len(block)>stop:
                raise ValueError('Out of reserved space')
            data[ptr:ptr+len(block)]=block
            data[run['start']:run['end']]=struct.pack('>II',0xde000000,0x06000000+dl)+packed[take:]
            ptr+=len(block)
            counts[part]=counts.get(part,0)+count
    return dict(new_vertices=counts,bytes_used=ptr-start,capacity=stop-start,added_triangles=2*sum(counts.values()))
