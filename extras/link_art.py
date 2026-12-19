"""Re-light the user's native Link palettes and fabrics in their original formats."""
from math import cos, sin, tau
import struct
from remaster.materials import bounds, sat, unpack


def recolor(data, tags, prefix):
    if prefix=='gLink':
        names=['HairTex','Tunic1Tex','Tunic2Tex','Tunic3Tex']
    elif prefix=='gLinkChild':
        names=['SkinTLUT','HandTLUT','WaistTex']
    else:
        names=['HeadTLUT','TLUT6','SkirtAndHatTex','CollarTex']
    edits={}
    for name in names:
        tag=tags[prefix+name]
        pos,w,h,size=bounds(tag)
        before=bytes(data[pos:pos+w*h*size])
        for i in range(w*h):
            x,y=i%w,i//w
            # A tileable diagonal weave and softer bands of folded cloth.
            weave=((0,-5,1,-2)[(x+y*2)%4]+4*cos(tau*(3*x/w+sin(tau*y/h)*.22)))
            if size==1:
                raw=before[i]
                data[pos+i]=sat(raw+(raw-216)*.18+weave,255)
                continue
            pixel=struct.unpack_from('>H',before,2*i)[0]
            if not pixel&1:
                continue
            r,g,b=unpack(pixel)
            if name=='HairTex':
                lock=sin(tau*(x*4/w+.23*sin(tau*y/h)))
                sheen=max(0,cos(tau*(y/h+.13*cos(tau*x/w))))**3
                r+=min(0,lock)*2
                g+=1+2*lock+3*sheen
                b+=2+2*lock+4*sheen
            elif name.endswith('TLUT'):
                # Preserve all expression indices, alpha, highlights and dark outlines.
                if b-r>6 and b>=g+3:
                    g+=min(3,(b-g)*.19)
                    b+=1
                elif r>=21 and r>=g+2 and g>=b+4:
                    g-=1
                    b+=2
            else:
                value=weave*.31-1+min(0,(g-22)*.16)
                r,g,b=(c+value for c in (r,g,b))
            packed=(sat(r,31)<<11)|(sat(g,31)<<6)|(sat(b,31)<<1)|1
            struct.pack_into('>H',data,pos+i*2,packed)
        edits[name]=sum(a!=b for a,b in zip(before,data[pos:pos+w*h*size]))
    return edits
