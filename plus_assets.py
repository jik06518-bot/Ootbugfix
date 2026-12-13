"""Generate bounded N64 UI text and numeric cells from the pinned OFL font."""
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

FONT_SHA = 'b986623e4ddef10755e04be39f8ea7bcb1dc08bfe8dd0aa6af395736f256ad4a'
DIGIT_BOUNDS = [(0,1,10,13), (1,1,5,13), (0,1,9,13), (1,1,9,14), (0,1,10,13),
                (1,1,9,14), (0,0,9,13), (0,1,9,13), (0,1,9,13), (0,1,9,13)]


def font_path(ref):
    path = ref / 'assets/fonts/Vazirmatn-Medium.ttf'
    if sha256(path.read_bytes()).hexdigest() != FONT_SHA:
        raise ValueError('Unexpected font')
    return path


def ink(font, text, size, w, h):
    face = ImageFont.truetype(str(font), size, layout_engine=ImageFont.Layout.RAQM)
    mask = Image.new('L', (256, 48))
    ImageDraw.Draw(mask).text((4, 2), text, font=face, fill=255, language='fa', direction='rtl')
    mask = mask.crop(mask.getbbox())
    if mask.width > w or mask.height > h:
        mask = mask.resize((min(w, mask.width), min(h, mask.height)), Image.Resampling.LANCZOS)
    return mask


def center(surface, mask, x, y):
    surface.paste(mask, (x - mask.width // 2, y - mask.height // 2))


def i4(image):
    data = image.tobytes()
    return bytes((a & 240) | (b >> 4) for a,b in zip(data[::2], data[1::2]))


def digits(font):
    # The advance and bounding box must not grow, even for narrow 1.
    result = bytearray()
    for ch,(x,y,r,b) in zip('۰۱۲۳۴۵۶۷۸۹', DIGIT_BOUNDS):
        tile = Image.new('L', (16,16))
        mask = ink(font, ch, 16, r-x, min(b-y,11))
        tile.paste(mask, (x + (r-x-mask.width)//2, b-mask.height))
        result.extend(i4(tile))
    return bytes(result)


def hint(font, keyboard):
    mask = Image.new('L',(144,16))
    labels = [('ثبت','Start'),('زبان','R')] if keyboard else [('بازگشت','B'),('تأیید','A')]
    for index,(text,button) in enumerate(labels):
        x = index*72
        center(mask, ink(font,text,13,43,13), x+25, 8)
        center(mask, ink(font,button,12,24,11), x+59, 8)
    # IA8, opaque letters and dark edging on the animated background.
    edge = mask.filter(ImageFilter.MaxFilter(3))
    return bytes((v & 240) | (a >> 4) for v,a in zip(mask.tobytes(),edge.tobytes()))


FOREST_NAME = 'بیشه بی خزان'
# US Rev 2, English locale. The two map layers use different texture formats.
FOREST_TILES = {
    16: [('map_point.KokiriForest', 0x5800, 128, 16, 'ia4'),
         ('map_position.KokiriForest', 0x16400, 80, 32, 'ia8')],
    910: [('place_title.g_pn_31', 0xd80, 144, 24, 'ia8')],
}


def forest_labels(index, data, ref):
    from ootfa.ui_textures_v2 import render_label, pack_texture
    font = ref / 'assets/fonts/Vazirmatn-Regular.ttf'
    out = bytearray(data)
    for key, start, w, h, fmt in FOREST_TILES[index]:
        def render(text):
            tiles, metrics = render_label({'id': key, 'target': text},
                                          [dict(width=w, height=h, format=fmt)], font)
            x, y, r, b = metrics['raster_ink_bbox']
            if not (0 < x < r < w and 0 < y < b < h):
                raise ValueError(f'Label exceeds {key}')
            return pack_texture(tiles[0], fmt)

        original = render('جنگل کوکیری')
        updated = render(FOREST_NAME)
        end = start + len(original)
        if data[start:end] != original or len(updated) != len(original) or updated == original:
            raise ValueError(f'Unexpected alpha3 label at {key}')
        out[start:end] = updated
    return bytes(out)


def map_contrast(data):
    # 22 English position labels. The RDP interpolates between cyan and black
    # using IA8 intensity. Extend only coverage for a one-pixel dark outline.
    start, size = 0x13c00, 80 * 32
    if len(data) != start + 22 * size:
        raise ValueError('Unexpected map labels')
    out = bytearray(data)
    for off in range(start, len(data), size):
        tile = data[off:off+size]
        alpha = Image.frombytes('L', (80,32), bytes(v & 15 for v in tile))
        outline = alpha.filter(ImageFilter.MaxFilter(3)).tobytes()
        out[off:off+size] = bytes(((v & 15) << 4) | a for v,a in zip(tile, outline))
    return bytes(out)


def ui(index, data, ref):
    if index in FOREST_TILES:
        localized = forest_labels(index, data, ref)
        return map_contrast(localized) if index == 16 else localized
    if index not in (14,939):
        return data
    font = font_path(ref)
    out = bytearray(data)
    if index == 939:
        out[0x34080:0x34980] = hint(font,False)
        return bytes(out)
    location = Image.new('L',(64,8))
    center(location,ink(font,'جای شما',10,62,8),32,4)
    out[0x8180:0x8280] = i4(location)
    # Top rows consist of 80 x 32 IA8 tiles, in column order. Reuse an
    # unlettered patch of the stone band without touching the edge or cursor.
    donor = data[0x8c80:0x9680]
    for base,count,label in [(0x8280,1,'تجهیزات'), (0x8c80,3,'انتخاب وسیله'),
                             (0xaa80,1,'نقشه'), (0xb480,3,'وضعیت ماجراجویی')]:
        width = 80 * count
        span = 40 if count == 1 else 55
        mask = Image.new('L',(width,20))
        center(mask,ink(font,label,14,2*span-5,16),width//2,10)
        for x in range(width//2-span,width//2+span):
            for y in range(2,20):
                pos = base + (x//80)*2560 + y*80 + x%80
                sample = donor[80*y + 25 + abs((x%70)-35)] >> 4
                light = 11 + sample // 4
                if y < 19:
                    light += (15-light)*mask.getpixel((x,y+1))//255
                level = light * (255-min(255,mask.getpixel((x,y))*5//4)) // 255
                out[pos] = (level << 4) | (data[pos] & 15)
    if len(out) != len(data):
        raise ValueError('UI segment size changed')
    return bytes(out)


def write_include(path, symbol, data):
    if len(data)%8:
        raise ValueError('Unaligned texture')
    words = [f'0x{data[i:i+8].hex()}ULL,' for i in range(0,len(data),8)]
    path.write_text('static const u64 '+symbol+'[] = {\n'+'\n'.join(words)+'\n};\n')


def generate(tree,ref):
    font = font_path(ref)
    file_select = tree/'src/overlays/gamestates/ovl_file_choose'
    write_include(file_select/'ootfa_keyboard_hint.inc','sOotfaKeyboardHint',hint(font,True))
    write_include(tree/'src/code/ootfa_digits.inc','sOotfaDigits',digits(font))
