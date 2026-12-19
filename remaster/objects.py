"""Whitelist original object banks and their exact writable fields."""
from pathlib import Path
import xml.etree.ElementTree as ET
import hashlib

from . import materials, detail
from .geometry import refine

BANKS = {
    498: ('gameplay_keep', '781636931145c73bef60a0e8c69ed681ee6d35737cfc7e836a237c38168d5007'),
    502: ('object_link_boy', '54130700f42296e210b987c19a312bb1c74ef303c13d57d0b829e1131cce5b07'),
    503: ('object_link_child', '5fbaee315da020f997f464b479a96a31c24e3491a1c306a37a3e1733d4cd7fa4'),
    506: ('object_okuta', 'cf0dc53cda6d2e6eb2bc2b0735f84c4891722ec48ccdf7165ce06948e1683af2'),
    518: ('object_horse', '3edd863839f82e1ea5fe8a182d10b1046b4a44fc186b322ea82ac9422f42bc35'),
    688: ('object_ma2', '34a19d25e319c84060cf34a63cbca6c580bbbd8b34ff95d1d44cec49df88fe61'),
    704: ('object_ma1', 'b8799ba692b7d3da4cfce1b9949cc5495e6f89b6529db01f4ceddabae7af36fa'),
}

PARTS = {
    502: ('gLinkAdult', 'HeadNear HatNear TorsoNear WaistNear RightLegNear LeftLegNear '
          'LeftHandHoldingMasterSwordNear RightHandHoldingHylianShieldNear '
          'BackHylianShieldMasterSheathNear BackHylianShieldSwordInSheathNear BackMasterSwordInSheathNear'),
    503: ('gLinkChild', 'HeadNear HatNear TorsoNear WaistNear RightShinNear LeftShinNear '
          'LeftFistAndKokiriSwordNear RightFistAndDekuShieldNear BackHylianShieldSwordInSheathNear '
          'BackDekuShieldKokiriSwordInSheathNear BackDekuShieldKokiriSheathNear BackKokiriSwordInSheathNear'),
    688: ('gMalonAdult', 'Head Torso ChestAndNeck'),
    704: ('gMalonChild', 'Head Chest'),
}


def banks(extended):
    return BANKS | detail.EXTRA if extended else BANKS


def transform(index, src, tree, extended=False):
    obj, expected = banks(extended)[index]
    if hashlib.sha256(src).hexdigest() != expected:
        raise ValueError(f'Unexpected model bank: {obj}')
    xml = ET.parse(Path(tree)/'assets/xml/objects'/f'{obj}.xml')
    tags = {t.get('Name'):t.attrib for t in xml.iter() if t.get('Name') and t.get('Offset')}
    buf, allowed = bytearray(src), bytearray(len(src))
    faces = moved = normals = textures = 0

    def permit(start, length):
        if start < 0 or start+length > len(src) or any(allowed[start:start+length]):
            raise ValueError(f'Overlapping or invalid area in {obj} at {start:#x}')
        allowed[start:start+length] = bytes([1])*length

    surfaces = list(materials.SURFACES.get(obj, {}).items())
    if extended:
        surfaces.extend(detail.SURFACES.get(index, {}).items())
    for kind, names in surfaces:
        for name in names.split():
            start,w,h,size = materials.bounds(tags[name])
            permit(start, w*h*size)
            materials.apply(buf, tags, name, kind)
            if size == 2 and any((buf[k]^src[k])&1 for k in range(start+1,start+w*h*size,2)):
                raise ValueError('Texture alpha changed')
            textures += 1
    prefix, parts = PARTS.get(index, ('',''))
    ci_pixels = ci_textures = 0
    if extended:
        if index in detail.ACCESSORIES:
            parts = detail.player_parts(tags, prefix, index)
        elif index in detail.PARTS:
            prefix, parts = detail.PARTS[index]
        for name in detail.indexed_names(index, tags):
            tag = tags[name]
            permit(int(tag['Offset'],16), int(tag['Width'])*int(tag['Height']))
            count = detail.sharpen(buf, tags, name)
            ci_pixels += count
            ci_textures += int(count > 0)
    for part in parts.split():
        name = prefix+part
        vtx = tags[name+'Vtx']
        base = int(vtx['Offset'],16)
        for i in range(int(vtx['Count'])):
            permit(base+16*i,6)
            permit(base+16*i+12,3)
        f,m,n = refine(buf,tags,name)
        faces += f
        moved += m
        normals += n
    if len(buf) != len(src) or any(not ok and old != new for ok,old,new in zip(allowed,src,buf)):
        raise ValueError(f'Write outside texture or position/normal fields in {obj}')
    if buf == src:
        raise ValueError(f'No change to {obj}')
    return bytes(buf), dict(name=obj, textures=textures, indexed_textures=ci_textures,
                            indexed_pixels=ci_pixels, triangles_checked=faces,
                            position_records=moved, normal_records=normals)
