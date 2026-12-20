"""Start at the post-win gate. After the scene setup, steer with the controller only."""
import struct


def script(folder):
    lines = ['600 610 0010 0 0']
    for t in (1100, 1400, 1700):
        lines.append(f'{t} {t+10} 0080 0 0')
    for t in range(2950, 4850, 90):
        lines.append(f'{t} {t+6} 0080 0 0')
    # Turn away from Ingo, ride down the east side, turn out toward the fence.
    lines.extend([
        '5010 5041 0000 79 0',
        '5042 5105 0000 0 79',
        '5072 5078 0080 0 0',
        '5106 5117 0000 79 0',
        '5118 5197 0000 0 79',
        '5198 5223 0000 -79 0',
        '5224 5277 0000 0 79',
        '5206 5212 0080 0 0',
    ])
    path = folder / 'gate.txt'
    path.write_text('\n'.join(lines)+'\n')
    return path, '4950,5030,5080,5120,5150,5180,5200,5220,5250,5280,5310,5400,5600,6000,6400,6600'


def verify_ride(trace):
    """Reject a staged approach, a missing gate start or a shortcut to the field."""
    assert not any(r['kind'] in ('approach', 'injected_player_position') for r in trace)
    waypoints = []
    for r in trace:
        if r['kind'] != 'observation' or r['scene'] != 99 or r['frame'] < 4900:
            continue
        x, _, z = struct.unpack('>fff', struct.pack('>III', *r['player_xyz_bits']))
        if not waypoints and 800 < x < 1000 and z < -1900:
            waypoints.append('gate')
        elif waypoints == ['gate'] and x > 700 and -1400 < z < -900:
            waypoints.append('track')
        elif waypoints == ['gate', 'track'] and x > 1500 and z > -900:
            waypoints.append('fence')
    assert waypoints == ['gate', 'track', 'fence'], waypoints
