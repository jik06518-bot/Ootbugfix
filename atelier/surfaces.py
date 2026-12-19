"""CC0 microdetail for a strict list of 32x32 RGBA5551 ground and stone textures."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import struct
import urllib.request

from PIL import Image

SOURCES = {
    'forest': ('forest_ground_04','50a4dda30875020c64385261aa7e00e2155b592302fa6794165f58fae73cbd2c'),
    'wall': ('rock_wall_08','9cd907e8d8ce9317bc51a840a9e87b547fdf768aa61f5288aaee0f6fbcaac2ac'),
}
# Native USA Rev 2 offsets relative to each decompressed scene, never ROM addresses.
TILES = {
    1025: {'forest':(0x18B98,0x1AB98,0x1B398,0x25898),'wall':(0x16B98,)},
    1027: {'forest':(0xAA50,0x18B50,0x19350,0x1B750),'wall':(0x10150,)},
    1035: {'forest':(0xE218,0xFE18,0x10618)},
    1268: {'forest':(0xD180,0xD980)},
}


def samples(folder):
    fields={}
    for key,(asset,expected) in SOURCES.items():
        file=folder/(key+'.jpg')
        if not file.exists():
            url=f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_diff_1k.jpg'
            with urllib.request.urlopen(url,timeout=30) as response:
                data=response.read(3000000)
        else:
            data=file.read_bytes()
        if sha256(data).hexdigest()!=expected: raise ValueError(f'Unexpected {asset} source')
        if not file.exists(): file.write_bytes(data)
        with Image.open(BytesIO(data)) as source:
            gray=source.convert('L').resize((32,32),Image.Resampling.LANCZOS)
            values=list(gray.getdata())
        mean=sum(values)/len(values)
        fields[key]=[max(-4,min(4,round((value-mean)/6))) for value in values]
    return fields


def enhance(scene,original,clean,fields):
    result=bytearray(original)
    for key,starts in TILES[scene].items():
        for start in starts:
            end=start+2048
            if end>len(original) or clean[start:end]!=original[start:end] or result[start:end]!=original[start:end]:
                raise ValueError(f'Tile mismatch {scene} at {start:x}')
            for i,shade in enumerate(fields[key]):
                pos=start+2*i
                pix=struct.unpack_from('>H',original,pos)[0]
                if not (pix&1): continue
                def mix(shift,tone=0):
                    return max(0,min(31,((pix>>shift)&31)+shade+tone))
                word=(mix(11)<<11)|(mix(6,int(key=='forest'))<<6)|(mix(1)<<1)|1
                struct.pack_into('>H',result,pos,word)
    return bytes(result)
