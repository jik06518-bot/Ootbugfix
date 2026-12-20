"""Build a small pause-local copy of the user's USA 1.2 file-select textures."""
from xml.etree import ElementTree
from plus_assets import write_include


def tiles(tree, dest):
    from extras.link64 import DMA, read_dma_table, unpack, checked
    rom = (tree/'baseroms/ntsc-1.2/baserom.z64').read_bytes()
    bank = checked(unpack(rom, read_dma_table(rom,DMA)[939]),
                   '92bf29df47c0b128ba78f6a0d40b77de8c65bb1cbca8edd969865f248fc35202',
                   'USA 1.2 title_static')
    xml = ElementTree.parse(tree/'assets/xml/textures/title_static.xml')
    textures = {node.get('Name'):node for node in xml.iter('Texture')}

    def asset(name, w, h, fmt):
        node = textures['gFileSel'+name+'Tex']
        if (int(node.get('Width')),int(node.get('Height')),node.get('Format')) != (w,h,fmt):
            raise ValueError(name)
        start = int(node.get('Offset'),16)
        size = w*h*(2 if fmt=='ia16' else 1)
        if not 0<=start<=len(bank)-size:
            raise ValueError('Invalid texture range')
        return bank[start:start+size]

    # Segment 1 belongs to the file selector. Never bind it while gameplay is loaded.
    # Shrink 20 tiles to four 120x20 IA8 strips, each smaller than 4 KiB TMEM.
    frame = bytearray(120*80)
    for index in range(20):
        row, col = divmod(index,4)
        w = 48 if col==3 else 64
        tex = asset(f'Window{index+1}',w,32,'ia16')
        for y in range(16):
            for x in range(w//2):
                top = 4*(y*w+x)
                px = (top,top+2,top+2*w,top+2*w+2)
                intensity,alpha = ((sum(tex[k+channel] for k in px)+34)//68 for channel in (0,1))
                frame[(16*row+y)*120+32*col+x] = (intensity<<4)|alpha
    parts = [('sClassicFrame',frame),('sClassicPlate',asset('NameBox',108,16,'ia16')),
             ('sClassicHalo',asset('BigButtonHighlight',72,24,'i8'))]
    if sum(len(data) for _,data in parts)!=14784:
        raise ValueError('Unexpected pause texture budget')
    for name,data in parts:
        write_include(dest/(name+'.inc'),name,data)
