"""Small fixed-resolution material adjustments in native N64 color formats."""
import struct

# Each entry is selected by its XML name, never a global ROM address.
SURFACES = {
    'gameplay_keep': {
        'gold': 'gLinkHairTex',
        'linen': 'gLinkTunic1Tex gLinkTunic2Tex gLinkTunic3Tex',
        'enamel': 'gHylianShieldDesignTex',
    },
    'object_link_boy': {
        'face': 'gLinkAdultHeadTLUT',
        'leather': 'gLinkAdultTLUT2',
        'cloth': 'gLinkAdultTLUT3 gLinkAdultSkirtAndHatTex',
        'metal': 'gLinkAdultTLUT4 gLinkAdultTLUT5 gLinkAdultGauntletPlate1Tex gLinkAdultGauntletPlate2Tex',
        'steel': 'gLinkAdultBowBodyTex',
    },
    'object_link_child': {
        'face': 'gLinkChildSkinTLUT',
        'leather': 'gLinkChildBeltTLUT gLinkChildDekuShieldBackTex',
        'metal': 'gLinkChildSwordsTLUT gLinkChildSwordTLUT gLinkChildHylianShieldBackTex gLinkChildGoronBraceletTex',
        'enamel': 'gLinkChildDekuShieldFrontTex gLinkChildFairyOcarinaTex',
        'linen': 'gLinkChildWaistTex',
    },
    'object_horse': {
        'mane': 'gEponaManeTex gEponaCrestTex gEponaHairTex gEponaFeatheringTex',
        'leather': 'gEponaSaddleTex gEponaSaddleFlapTex gEponaSaddleLipTex gEponaSaddleGirthTex',
        'metal': 'gEponaHorseshoeTex',
        'coat': 'gEponaNeckTex gEponaChestTex gEponaShoulderTex gEponaThighTex',
    },
    'object_ma1': {'cloth':'gMalonChildDressTLUT', 'gold':'gMalonChildHairTLUT'},
    'object_ma2': {'cloth':'gMalonAdultClothesTLUT gMalonAdultFrontDressTex', 'gold':'gMalonAdultHairTLUT'},
    'object_okuta': {'scales':'gOctorokRoughSkinTex gOctorokScalesTex gOctorokStripesTex gOctorokFinTex'},
}


def bounds(t):
    start = int(t['Offset'],16)
    w, h = int(t['Width']), int(t['Height'])
    return start, w, h, {'rgba16':2, 'i8':1}[t['Format']]


def sat(n, top):
    return min(top, max(0, round(n)))


def unpack(n):
    return (n >> 11, n >> 6 & 31, n >> 1 & 31)


def tone(raw, kind, detail):
    if not raw & 1:
        return raw
    r,g,b = unpack(raw)
    y = (2*r + 5*g + b) / 8
    # Keep black outlines, whites, alpha and expression indices intact.
    if y <= 2 or y >= 30:
        return raw
    shift = (y-16)*.09 + detail
    tint = (0,0,0)
    if kind == 'face':
        if b > r + 2 and b > g:
            tint = (-1, 0, 2)
        elif r > g and g >= b:
            shift = (y-19)*.064
            tint = (0, .35, .50)
    elif kind in ('gold','leather'):
        tint = (.6, .25, -1 if kind=='gold' else -.45)
    elif kind in ('metal','mane'):
        tint = (-.5, .15, .95)
    elif kind in ('scales','enamel'):
        tint = tuple((c-y)*.14 for c in (r,g,b))
    elif kind == 'cloth':
        shift = (y-19)*.15 + detail
    delta = [sat(c+max(-3,min(3,shift+t)),31) for c,t in zip((r,g,b),tint)]
    return (delta[0]<<11) | (delta[1]<<6) | (delta[2]<<1) | (raw & 1)


def apply(data, tags, name, kind):
    start,w,h,size = bounds(tags[name])
    src = bytes(data[start:start+w*h*size])
    if len(src) != w*h*size:
        raise ValueError(name)
    palette = 'TLUT' in name
    raw = [v for v, in struct.iter_unpack('>H', src)] if size == 2 else src
    lum = [sum(unpack(n))/3 for n in raw] if size == 2 else raw
    for i, pixel in enumerate(raw):
        x,y = i%w, i//w
        detail = 0
        if not palette and 0 < x < w-1 and 0 < y < h-1:
            adj = [j for j in (i-w,i+w,i-1,i+1) if size == 1 or raw[j]&1]
            if adj:
                detail = (lum[i] - sum(lum[j] for j in adj)/len(adj)) * .42
        if size == 2:
            if not palette and kind in ('mane','gold'):
                # Narrow highlights follow gentle bends in the hair, not a grid.
                detail += (0,1,1,0,-1,-1,0,0)[(x+y//5)%8]
            value = tone(pixel, kind, detail)
            struct.pack_into('>H', data, start+2*i, value)
        else:
            if kind == 'linen':
                # Preserve the tunic's environment color and shade its weave.
                weave = (0,-3,-9,-4)[(x+2*y)%4]
                delta = (pixel-220)*.28 + detail + weave - 4
            else:
                delta = (pixel-155)*.14 + detail
            data[start+i] = sat(pixel+max(-24,min(16,delta)),255)
