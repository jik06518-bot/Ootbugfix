"""The post-race controller test must reject the staged shortcuts."""
import struct
import unittest

from qa.gate_run import verify_ride


def sample(frame, x, z):
    return dict(kind='observation', frame=frame, scene=99,
                player_xyz_bits=struct.unpack('>III', struct.pack('>fff', x, 0, z)))


class GateTest(unittest.TestCase):
    def setUp(self):
        self.route = [sample(4950, 890, -2080), sample(5140, 1100, -1200), sample(5220, 1650, -100)]

    def test_ordered_ride(self):
        verify_ride(self.route)
        for missing in range(3):
            with self.assertRaises(AssertionError):
                verify_ride(self.route[:missing] + self.route[missing+1:])

    def test_reject_position_writes(self):
        for kind in ('approach', 'injected_player_position'):
            with self.assertRaises(AssertionError):
                verify_ride([{'kind': kind}] + self.route)
