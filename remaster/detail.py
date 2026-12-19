"""Additional USA 1.2 materials and meshes. No additional runtime draw calls."""
import struct
from .materials import unpack

EXTRA = {
    668: ('object_sa', '241543147cb552b72feba3280f77ffb88ca44f016587712a033d318405abc6ee'),
    672: ('object_in', 'a432dae6d1d27e7f79681623903bac71d0a132c1043e50c272306b0a80c4233f'),
}

SURFACES = {
    502: {'metal': 'gLinkAdultHookshotMetalTex gLinkAdultHookshotChainTex gLinkAdultHoverBootsJetTex',
          'leather': 'gLinkAdultTLUT1 gLinkAdultHoverBootsHeelTex',
          'cloth': 'gLinkAdultCollarTex gLinkAdultHoverBootsFeatherTex'},
    503: {'leather': 'gLinkChildSlingshotTex',
          'gold': 'gLinkChildKeatonMaskEarTex gLinkChildGoronMaskHairTex',
          'enamel': 'gLinkChildMaskOfTruthTex gLinkChildMaskOfTruthCurveTex',
          'cloth': 'gLinkChildBunnyHoodTex gLinkChildBunnyHoodEarTex'},
    506: {'scales': 'gOctorokSnoutConnectionTex gOctorokArmTex gOctorokProjectileTex'},
    518: {'face': 'gEponaEyeTLUT', 'coat': 'gEponaNostrilsTex gEponaForeheadTex'},
    668: {'face': 'gSariaEyeTLUT gSariaSkinTLUT', 'cloth': 'gSariaClothesTLUT',
          'enamel': 'gSariaFairyOcarinaTex'},
    672: {'face': 'gIngoHeadTLUT', 'cloth': 'gIngoAdultEraTLUT',
          'leather': 'gIngoBasketTex gIngoBasketInsideTex', 'metal': 'gIngoPitchforkTex'},
    688: {'face': 'gMalonAdultFaceTLUT', 'leather': 'gMalonAdultBasketTex'},
    704: {'face': 'gMalonChildEyeTLUT'},
}

PARTS = {
    668: ('gSaria', 'Head Chest Waist RightShoulder LeftShoulder LeftHand RightHand RightHandAndOcarina'),
    672: ('gIngo', 'ChildEraHead ChildEraMustache ChildEraChest ChildEraTorso ChildEraBasket '
          'ChildEraPitchFork AdultEraHead AdultEraMustache AdultEraChest AdultEraTorso'),
}

# Each mesh has its own vertex array. Avoid unrelated demo or unused geometry.
ACCESSORIES = {
    502: 'RightHandHoldingBowFirstPerson RightHandHoldingHookshotFirstPerson '
         'LeftGauntletPlate2 LeftGauntletPlate3 RightGauntletPlate2 RightGauntletPlate3 '
         'LeftHoverBoot RightHoverBoot',
    503: 'SkullMask SpookyMask KeatonMask MaskOfTruth GoronMask ZoraMask GerudoMask BunnyHood',
}

# Never resample a shared color table as if it were an image. Stay within
# the colors already used by the particular expression or piece of gear.
INDEXED = {
    502: ('gLinkAdult', 'Eyes Mouth Nose Ear HylianShieldBack MasterSheath Sword ArmGauntlet '
          'Belt Boot Tunic Leg IronBoot HookshotDesign'),
    503: ('gLinkChild', 'Eyes Mouth Nose Ear KokiriSwordSheath SwordJewel MasterSword '
          'Belt Boot LowerBoot'),
    518: ('gEpona','Eye'),
}


def player_parts(tags, prefix, index):
    parts = sorted(n[len(prefix):-2] for n in tags if n.startswith(prefix)
                   and n.endswith(('NearDL','FarDL')) and n[:-2]+'Vtx' in tags)
    return ' '.join(parts+ACCESSORIES[index].split())


def indexed_names(index, tags):
    if index in INDEXED:
        prefix, stems = INDEXED[index]
        for name, tag in tags.items():
            if (tag.get('Format') == 'ci8' and name.startswith(prefix)
                    and name[len(prefix):].startswith(tuple(stems.split()))):
                yield name


def sharpen(buf, tags, name):
    """Fixed-resolution CI8 edge contrast with the existing palette and opacity."""
    tag = tags[name]
    start, at = (int(tag[k],16) for k in ('Offset','TlutOffset'))
    w,h = int(tag['Width']),int(tag['Height'])
    pal, = [v for v in tags.values() if v.get('Format')=='rgba16' and int(v['Offset'],16)==at]
    count = int(pal['Width'])*int(pal['Height'])
    tex = bytes(buf[start:start+w*h])
    if not 0 <= at < at+2*count <= len(buf) or max(tex)>=count or len(tex)!=w*h:
        raise ValueError(f'Bad indices or palette at {name}')
    palette = struct.unpack_from(f'>{count}H',buf,at)
    colors = list(map(unpack,palette))
    lum = [(2*r+5*g+b)/8 for r,g,b in colors]
    used = sorted(set(tex))
    variants = {}
    for i, current in enumerate(tex):
        if not (palette[current]&1) or i%w in (0,w-1) or not w<=i<w*(h-1):
            continue
        adj = [tex[j] for j in (i-w,i+w,i-1,i+1) if palette[tex[j]]&1]
        if not adj:
            continue
        gain = .45 if 'Eye' in name or 'Mouth' in name else .58
        shift = max(-3,min(3,round((lum[current]-sum(lum[j] for j in adj)/len(adj))*gain)))
        if not shift:
            continue
        key = current,shift
        if key not in variants:
            best, score = current, 8*shift*shift
            for candidate in used:
                if not palette[candidate]&1:
                    continue
                r,g,b = (x-y for x,y in zip(colors[candidate],colors[current]))
                if max(abs(r),abs(g),abs(b))>3:
                    continue
                error = 2*(r-shift)**2 + 5*(g-shift)**2 + (b-shift)**2
                if error < score:
                    best,score = candidate,error
            variants[key] = best
        buf[start+i] = variants[key]
    return sum(a!=b for a,b in zip(tex,buf[start:start+w*h]))
