import struct
import unittest
from inspect_rom import MAGIC, normalize, segment


class Preflight(unittest.TestCase):
    def test_orders(self):
        for raw in ("8037124001020304", "3780401202010403", "4012378004030201"):
            self.assertEqual(normalize(bytes.fromhex(raw)), MAGIC + bytes(range(1, 5)))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            normalize(bytes(8))

    def test_dma(self):
        data = bytearray(0x8000)
        struct.pack_into(">4I", data, 0x7960, 100, 120, 200, 0)
        self.assertEqual(segment(data, 0), ("0x64", "0x78", "0xc8", "0xdc"))
        struct.pack_into(">4I", data, 0x7960, 100, 120, len(data)-1, 0)
        with self.assertRaises(ValueError):
            segment(data, 0)
