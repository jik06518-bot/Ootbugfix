"""Audit the entire output image for all three old and updated forest textures."""
import hashlib
import json
from pathlib import Path
import re
import sys
from ootfa.rom import extract_dma_file, read_dma_table, parse_message_table
from ootfa.messages import decode_message
from ootfa.ui_textures_v2 import render_label, pack_texture

ref = Path(sys.argv[1])
english = Path('private/us12.z64').read_bytes()
dma = read_dma_table(english, 0x7960)
entries = parse_message_table(extract_dma_file(english, dma[27]), extract_dma_file(english, dma[22]), 0xfda5c)
bank = {}
for path, digest in json.loads((ref / 'native/oot_v10_v07_font/fit-pins.json').read_text())['translations'].items():
    raw = (ref / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(path)
    for row in json.loads(raw)['entries']:
        bank[row['id']] = ' '.join(row['texts'])

names = set()
for row in entries:
    words = ' '.join(t['text'] for t in decode_message(bytes.fromhex(row['data_hex'])) if t['type'] == 'text')
    if re.search(r'Kokiri\s*Forest', words, re.I):
        names.add(row['id'])
if names != {'0x1018', '0x109A'} or any('بیشهٔ بی‌خزان' not in bank[i] for i in names):
    raise ValueError('Unexpected named locations in dialogue')
if any('جنگل کوکیری' in s for s in bank.values()):
    raise ValueError('Old name in dialogue')

tiles = {}
for w, h, fmt, idx, offset in [(128,16,'ia4',16,0x5800), (80,32,'ia8',16,0x16400), (144,24,'ia8',910,0xd80)]:
    for old, label in enumerate(['بیشه بی خزان', 'جنگل کوکیری']):
        images, _ = render_label(dict(id='check',target=label),[dict(width=w,height=h,format=fmt)],
                                 ref/'assets/fonts/Vazirmatn-Regular.ttf')
        raw = pack_texture(images[0],fmt)
        if w == 80:
            # Independent per-pixel check of the map's IA8 outline.
            tiles[raw] = []
            def pixel(x, y):
                return raw[y*w+x] & 15 if 0 <= x < w and 0 <= y < h else 0
            raw = bytes((pixel(x,y) << 4) | max(pixel(x+i,y+j) for i in (-1,0,1) for j in (-1,0,1))
                        for y in range(h) for x in range(w))
        tiles[raw] = [] if old else [(idx,offset)]

rom = Path('private/ootfa-us12-plus.z64').read_bytes()
found = {t: [] for t in tiles}
for i, entry in enumerate(read_dma_table(rom, 0x7960)):
    raw = extract_dma_file(rom, entry)
    for tile in tiles:
        off = raw.find(tile)
        while off >= 0:
            found[tile].append((i,off))
            off = raw.find(tile,off+1)
if found != tiles:
    raise ValueError(list(found.values()))
print('Both named messages verified. All 3 new textures found at their expected addresses, no old tiles remain.')
