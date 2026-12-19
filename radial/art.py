"""Generate a mirrored IA4 dial and Persian I4 labels at build time."""
from math import atan2, hypot, pi
from PIL import Image
from plus_assets import center, font_path, i4, ink


def dial(x, y):
    x, y = x + .5, y + .5
    r = hypot(x, y)
    if r > 79:
        return 0
    seam = abs(atan2(y, x) % (pi / 4) - pi / 8) * r
    if r > 77 or 33 < r < 34.5:
        light = 7
    elif r > 75 or r < 36 or seam < 1:
        light = 0
    else:
        light = 1 if r < 69 else 2
    return (light * 2 + 1) * 17


def generate(path, ref):
    font = font_path(ref)
    labels = []
    with path.open('w') as f:
        def array(name, tile):
            data = i4(tile)
            assert not len(data) % 8 and len(data) <= 4096
            f.write(f'static const u64 {name}[] = {{\n')
            for i in range(0, len(data), 8):
                f.write(f'0x{data[i:i+8].hex()}ULL,\n')
            f.write('};\n')

        quarter = Image.new('L', (80,80))
        quarter.putdata([dial(x,y) for y in range(80) for x in range(80)])
        array('sWheelFace',quarter)
        marker = Image.new('L', (32,32))
        marker.putdata([max(0,min(255,round((16-hypot(x-15.5,y-15.5))*255)))
                        for y in range(32) for x in range(32)])
        array('sWheelMark',marker)
        for i, text in enumerate(('ابزارها', 'توشه', 'چپ', 'پایین', 'راست',
                                  'صفحه', 'لغو', 'بسته', 'خالی', 'جای ابزار', 'R', 'B', 'C')):
            mask = ink(font,text,14 if i < 2 else 13,88 if i == 7 else 54,16)
            tile = Image.new('L', ((mask.width+15)//16*16,16))
            center(tile,mask,tile.width//2,8)
            array(f'sWheelLabel{i}',tile)
            labels.append(f'{{sWheelLabel{i},{tile.width},16,{mask.width}}}')
        f.write('static const FaLabel sWheelText[] = {\n'+',\n'.join(labels)+'\n};\n')
