"""Private 160x160 RGBA32, with three lines of type and nine native I4 masks."""
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from PIL import ImageFont

REPAIR = 'dc2bb89d5a3100fe33366b93d84a4612e5502c12c152aca18a54be42df178e7f'
BOLD = 'f635fdbea28f265de395ba83b4b1570dcf2f58d13c65469e61903b1c2d2ae723'
TITR = 'e542e42a13aec2faccea2aa891886a55265a9af94d2fa5d537a99cb16b36cf9f'
BASE_OBJECT = 'eea3c85263f897bcfc512048fe9dc87c9323334fc6e8d19e92e4d98330323159'
CAPTION = '218f84f09cbd8f6470208de701dff3a7993f5d1d516cdabfa0919ad16d311e7a'
LOGO, COPYRIGHT, MASK, FLAME = 0x300, 0x19300, 0x19B00, 0x1E300


def glyphs(font, text, w, h):
    # Shape the complete run, including joins, before scaling to its game cell.
    face = ImageFont.truetype(str(font), 192, layout_engine=ImageFont.Layout.RAQM)
    mask = face.getmask(text, mode='L', language='fa', direction='rtl')
    return subprocess.check_output(
        ['convert','-size','%dx%d'%mask.size,'-depth','8','gray:-','-trim','+repage',
         '-resize',f'{w}x{h}!', '-depth','8','gray:-'], input=bytes(mask))


def encode(original, folder):
    png = (folder/'repair.png').read_bytes()
    font = folder/'Vazirmatn-Bold.ttf'
    heavy = folder/'titr.ttf'
    for data,expected in [(png,REPAIR),(font.read_bytes(),BOLD),(heavy.read_bytes(),TITR)]:
        if sha256(data).hexdigest()!=expected:
            raise ValueError('Unexpected title inputs')
    if sha256(original).hexdigest()!='6a45a59a4b7718bede67369a5434be3f011fbc1752173f2c676255d2da4e07b3':
        raise ValueError('Expected the original USA 1.2 logo')
    fill = subprocess.check_output(
        ['convert','png:-','-resize','160x160','-depth','8','rgba:-'],input=png)
    letters = glyphs(font,'افسانه',56*4,22*4) + glyphs(heavy,'زلدا',66*4,46*4)
    letters += glyphs(font,'اوکارینای زمان',90*4,17*4)
    with TemporaryDirectory() as tmp:
        exe = Path(tmp)/'texture'
        subprocess.run(['cc','-std=c99','-Wall','-Werror','-O2',Path(__file__).with_name('texture.c'),
                        '-o',exe],check=True)
        rgba = subprocess.check_output([exe],input=original+fill+letters)
    if len(rgba)!=COPYRIGHT-LOGO:
        raise ValueError('Bad RGBA32 length')
    verify_layout(rgba)
    return rgba


def verify_layout(rgba):
    def pixel(x, y):
        pos = (160*y+x)*4
        return rgba[pos:pos+4]

    # The upper-left patch used to have a bright crescent from the Latin Z.
    for y in range(64,73):
        for x in range(20,27):
            r,g,b,a = pixel(x,y)
            if a<240 or b<=max(r,g):
                raise ValueError('Unfilled shield')
    # The rightmost alef should be continuous across the complete stem.
    for y in range(124,136):
        r,g,b,a = pixel(156,y)
        if min(r,g)<145 or a<220:
            raise ValueError('Broken subtitle stem')
    for top,bottom in ((29,51),(62,108),(124,141)):
        edge = max((x for x in range(90,160) for y in range(top,bottom)
                    if pixel(x,y)[0]>165 and pixel(x,y)[3]>127),default=-1)
        if not 155<=edge<=156:
            raise ValueError('Title line out of alignment')


def title_object(data, original, folder):
    if sha256(data).hexdigest() != BASE_OBJECT:
        raise ValueError('Expected the original Persian USA 1.2 title object')
    rgba = encode(original[LOGO:COPYRIGHT], folder)
    # Match the En_Mag grid starting at screen (64, 0). Compute coverage
    # before tiling to keep the nine scrolling effect textures seamless.
    field = bytearray(192*192)
    for y in range(160):
        start = (20 + y)*192 + 16
        field[start:start+160] = rgba[y*640+3:(y+1)*640:4]
    coverage = subprocess.check_output(
        ['convert', '-size', '192x192', '-depth', '8', 'gray:-', '-blur', '0x4',
         '-evaluate', 'multiply', '1.55', '-depth', '8', 'gray:-'], input=field)
    masks = bytearray()
    for by in range(0, 192, 64):
        for bx in range(0, 192, 64):
            for y in range(by, by+64):
                start = y*192 + bx
                row = coverage[start:start+64]
                masks.extend((hi & 0xF0) | (lo >> 4) for hi, lo in zip(row[::2], row[1::2]))
    if len(masks) != FLAME - MASK:
        raise ValueError('Bad I4 size')
    return data[:LOGO] + rgba + data[COPYRIGHT:MASK] + masks + data[FLAME:]


def clear_subtitle(actor):
    offset, length = 10352, 160*24
    if sha256(actor[offset:offset+length]).hexdigest()!=CAPTION:
        raise ValueError('Unrecognized Persian title overlay')
    # The caption now shares the RGBA32 pass. Leave the actor, its
    # instruction stream and the address of the I8 slot intact.
    return actor[:offset]+bytes(length)+actor[offset+length:]
