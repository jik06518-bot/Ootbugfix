"""Synthetic geometry checks without game assets."""
import struct
import unittest

from extras.curves import midpoint,packet,triangles,VERTEX
from extras.link_check import stream


class DetailTests(unittest.TestCase):
    def test_curved_edge(self):
        a=(0,0,0,0,0,12,-60,110,0,255)
        b=(400,0,0,0,200,12,60,110,0,255)
        _,mid=midpoint(a,b)
        self.assertEqual(mid[0],200)
        self.assertTrue(0<mid[1]<=25)
        self.assertEqual(mid[3:6],(0,100,12))
        self.assertEqual(midpoint(b,a)[1],mid)
        self.assertIsNone(midpoint(a,(*b[:-1],0)))
        self.assertIsNone(midpoint(a,(20,*b[1:])))

    def test_display_list_return_and_cache(self):
        def command(op, value=0):
            return struct.pack('>II',op,value)
        faces=[(0,3,2),(3,1,2),(2,1,0)]
        end=command(0xdf000000)
        data=command(0x01003006,0x06000040)+command(0xde000000,0x06000020)+packet(faces[-1:])+end
        data+=command(0x01001008,0x06000070)+packet(faces[:2])+end
        data=data.ljust(0x40+4*VERTEX.size,b'\0')
        actual=list(stream(data,0,0x20,0x80))
        self.assertEqual(actual,[tuple((0,0x40+i*16) for i in t) for t in faces])
        with self.assertRaises(ValueError):
            list(stream(data,0,0x20,0x70))
        with self.assertRaises(ValueError):
            list(triangles(0x05000205,0))
