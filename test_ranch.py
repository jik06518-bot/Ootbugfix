"""Tests for the isolated pre-rental save and controller-only trace guard."""
import struct
import unittest

from qa.ranch import pre_rental, validate, swap
from qa.save_slots import slot, checksum


def save(owned=False):
    data = bytearray(32768)
    for n in (0,3):
        part = slot(data,n)
        part[28:34] = b'ZELDAZ'
        part[0xed6] = int(owned)
        struct.pack_into('>H',part,len(part)-2,checksum(part))
    return bytes(swap(data))


class RanchTests(unittest.TestCase):
    def test_isolated_copy(self):
        raw = save()
        edited = swap(pre_rental(raw))
        self.assertEqual(raw,save())
        for i in range(6):
            s = slot(edited,i)
            if i not in (0,3):
                self.assertEqual(s,slot(swap(raw),i))
                continue
            self.assertEqual(checksum(s),int.from_bytes(s[-2:],'big'))
            self.assertEqual(s[0x35],99)
            self.assertEqual(s[0x7b],8)
            self.assertTrue(s[0xa6]&32)
            self.assertFalse(s[0xed6]&1)
        with self.assertRaises(ValueError):
            pre_rental(save(True))

    def test_no_injection_or_premature_win(self):
        cfg = dict(kind='external_fixture_config', scene_injection_requested=False,
                   position_injection_requested=False)
        events = [cfg]+[dict(kind='ranch',frame=t,scene=67,age=0,night=0,rupees=99,
                              song=1,ocarina=8,owned=0,race=0,cheats=0) for t in range(2010,2281,30)]
        self.assertEqual(validate(events),10)
        for key in ('scene_injection_requested','position_injection_requested'):
            with self.assertRaises(ValueError):
                validate([{**cfg,key:True}]+events[1:])
        for key in ('owned','race','cheats','night'):
            with self.assertRaises(ValueError):
                validate(events[:-1]+[{**events[-1],key:1}])
        with self.assertRaises(ValueError):
            validate(events[:3])
