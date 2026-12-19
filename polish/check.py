"""Audit color edits in every selectable model and retain Atelier safety checks."""
import struct
import crunch64
from atelier.pack import BASE
from atelier.verify import bank_checks
from .prepare import BLADES


def check_banks(rom):
    bank_checks(rom)
    for profile,pair in enumerate(BLADES):
        start=BASE+4096*profile
        count=struct.unpack_from('>I',rom,start+4)[0]
        files={f:(a,b) for f,a,b in struct.iter_unpack('>III',rom[start+16:start+16+count*12])}
        for age,items in enumerate(pair):
            a,b=files[502+age]
            player=crunch64.yaz0.decompress(rom[a:b])
            for i,offset in enumerate(items):
                expected=0xbfe7ffff if profile==4 and not age and i==0 else 0xffffffff
                if offset%8 or struct.unpack_from('>II',player,offset)!=(0xfa000000,expected):
                    raise ValueError(f'Blade color command {profile}/{age}/{offset:#x}')
    print('All blade commands match the 5 profiles at both ages')
