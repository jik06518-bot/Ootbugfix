"""Small synthetic tests. No game files or compiler required."""
import struct
import unittest
from unittest.mock import patch
from hashlib import sha256

from remaster import geometry, map_ink, materials


class MapInk(unittest.TestCase):
    def test_all_areas_and_outlines(self):
        # Original alpha3 holds opacity in the low nibble. G11 stored it
        # in the high nibble and dilated alpha into the surrounding area.
        prefix = b'x'*map_ink.START
        codes = bytes(range(16)) * (map_ink.COUNT*map_ink.SIZE//16)
        raw = prefix + bytes(0xf0 | c for c in codes)
        plus = prefix + bytes(c << 4 | 15 for c in codes)
        changed = map_ink.labels(raw, False)
        self.assertEqual(changed, map_ink.labels(plus, True))
        self.assertEqual(changed[:len(prefix)],prefix)
        curve = [v & 15 for v in changed[len(prefix):len(prefix)+16]]
        self.assertEqual(curve,sorted(curve))
        self.assertEqual((curve[0],curve[-1]),(0,15))
        self.assertGreater(curve[7],7)
        self.assertTrue(all(c >= i for i,c in enumerate(curve)))
        with self.assertRaises(ValueError):
            map_ink.labels(plus[:-1], True)
        with self.assertRaises(ValueError):
            map_ink.labels(raw, True)

    def test_exact_rgb_write(self):
        code = bytes.fromhex('3c0efa003c0196ff') + bytes(16) + bytes.fromhex('3421ff0024060050')
        with patch.dict(map_ink.OVERLAYS, {sha256(code).hexdigest(): 4}):
            new = map_ink.recolor(code)
            self.assertEqual([i for i,(a,b) in enumerate(zip(code,new)) if a!=b],[6,7,26])
            self.assertEqual(new[6:8], bytes.fromhex('5a2c'))
            self.assertEqual(new[26:28],bytes.fromhex('1100'))
            with self.assertRaises(ValueError):
                map_ink.recolor(new)


class Models(unittest.TestCase):
    def test_cache_slots_and_matrix_change(self):
        words = [0x01003006,0x06000000, 0xDA380003,0x0D000040,
                 0x01001006,0x06000030, 0x06000204,0x00040200,
                 0xDF000000,0]
        tri = list(geometry.faces(struct.pack('>10I',*words),0,0,64))
        self.assertEqual(tri[0],((0,0),(0,16),(0x0D000040,48)))
        self.assertEqual(tri[1],tri[0][::-1])
        with self.assertRaises(ValueError):
            list(geometry.faces(struct.pack('>10I',*words),0,0,48))

    def test_boundary_vertices_stay_fixed(self):
        buf = bytearray(48)
        for i,p in enumerate([(0,0,0),(100,0,0),(0,100,0)]):
            struct.pack_into('>hhh6xbbbB',buf,16*i,*p,0,0,126,255)
        buf.extend(struct.pack('>6I',0x01003006,0x06000000,0x05000204,0,0xDF000000,0))
        tags = {'LimbVtx':{'Offset':'0','Count':'3'},'LimbDL':{'Offset':'30'}}
        before = bytes(buf)
        self.assertEqual(geometry.refine(buf,tags,'Limb'),(1,0,0))
        self.assertEqual(buf,before)

    def test_transparency_and_range(self):
        src = struct.pack('>4H',0x8000,0xbda9,0x0001,0xffff)
        data = bytearray(src)
        tags = {'Hair':{'Width':'2','Height':'2','Format':'rgba16','Offset':'0'}}
        materials.apply(data,tags,'Hair','gold')
        self.assertNotEqual(data,src)
        self.assertEqual(data[:2],src[:2])
        self.assertEqual(data[4:],src[4:])
        self.assertEqual([c&1 for c in data[1::2]],[c&1 for c in src[1::2]])


class PaletteDetail(unittest.TestCase):
    def setUp(self):
        # Greys 5, 6, 7, 11 and a transparent 9. The 11 entry is absent
        # from this image, so it must never be introduced by sharpening.
        values = [(v*0x842) | (v!=9) for v in (5,6,7,11,9)]
        self.data = bytearray([0,2,4,0,1,0,0,0,2])+struct.pack('>5H', *values)
        self.tags = {'Eye':dict(Offset='0',Format='ci8',TlutOffset='9',Width=3,Height=3),
                     'Palette':dict(Offset='9',Format='rgba16',Width=5,Height=1)}

    def test_existing_palette_colors_and_alpha(self):
        from remaster.detail import sharpen
        before = bytes(self.data)
        self.data[4] = 2
        sharpen(self.data,self.tags,'Eye')
        self.assertEqual(self.data[9:],before[9:])
        self.assertEqual(self.data[2],4)
        self.assertLessEqual(set(self.data[:9]),set(before[:9]))
        self.assertEqual(self.data[:4],before[:4])
        self.assertEqual(self.data[5:9],before[5:9])

    def test_sharpen_preserves_feature_and_validates_references(self):
        from remaster.detail import sharpen
        self.data[:9] = bytes([0,0,2,0,1,0,0,0,4])
        self.assertEqual(sharpen(self.data,{'Shield':self.tags['Eye'],'Palette':self.tags['Palette']},'Shield'),1)
        self.assertEqual(self.data[4],2)
        self.data[1] = 5
        with self.assertRaises(ValueError):
            sharpen(self.data,self.tags,'Eye')
