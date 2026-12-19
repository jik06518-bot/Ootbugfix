"""Private wheel build for the Persian USA 1.2 Field + OOT3D variant."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from extras.link64 import (checked, transplant, digest, DONOR, DONOR_IMAGE, DMA,
                           apply_patch, read_dma_table, unpack, REVISIONS)
from remaster.build import pack_models
from extras.link import repack
from remaster.map_ink import labels
from remaster.objects import banks

WORK = Path('private/wheel')
NAME = 'ootfa-us12-oot3d-wheel'
PREVIOUS = '05114e3b2527f541ed96df585945e9a24828b21aab9abc2cc60771f3ddfdb1ed'


def build(ref, flips, images_only):
    tree = WORK / 'tree'
    linker = (WORK / 'wheel.map').read_text()

    def symbol(name):
        return int(re.search(r'0x([a-f0-9]+)\s+'+name+r'\b',linker)[1],16)

    # z_play is linked after Player_DrawImpl but before the player data tables.
    # Check every transplanted word again using the resulting linker delta.
    if symbol('_codeSegmentStart') != 0x800116e0 or symbol('Player_DrawImpl') != 0x8007b1f8:
        raise ValueError('Unexpected player code placement')
    delta = symbol('gPlayerLeftHandBgsDLs') - 0x800fcc48
    source = checked(Path('private/us12.z64').read_bytes(), REVISIONS['12'][1], 'US 1.2')
    us10 = checked(Path('private/us10.z64').read_bytes(), REVISIONS['10'][1], 'US 1.0')
    prior = checked(Path('private/link64/ootfa-us12-oot3d-link-field.z64').read_bytes(), PREVIOUS, 'Link Field')
    raw = checked((WORK / 'private/ootfa-us12-plus.z64').read_bytes(),
                  '6ad978cd728444fad8497738924ac1850ef9a4d4f82e6129558cb34ef4a57231', 'wheel build')
    # Compile the ink directly in the pause overlay so Yaz0 can grow naturally.
    table = read_dma_table(raw,DMA)
    tile = table[16]
    if tile.is_compressed or bytes.fromhex('3c0efa003c015a2c') not in unpack(raw,table[33]):
        raise ValueError('Unexpected map rendering or label layout')
    inked = bytearray(raw)
    inked[tile.rom_start:tile.rom_start+tile.size] = labels(unpack(raw,tile), True)
    base, _ = pack_models(bytes(inked), DMA, tree, ref, False)
    base, _ = repack(base, tree)
    patch = Path('private/inbox/Oot3dLink64.bps')
    checked(patch.read_bytes(), DONOR, 'OOT3D patch')
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        tmp = Path(tmp)
        donor = tmp / 'donor.z64'
        subprocess.run([flips,'--apply',patch,'private/us10.z64',donor],check=True)
        result, free = transplant(base, us10, checked(donor.read_bytes(),DONOR_IMAGE,'donor'), True, delta)
        old, new = (read_dma_table(rom,DMA) for rom in (prior,result))
        for i in {11,12,14,15,16,17,20,22,502,503,805,939,940,*range(880,937),*banks(True)}:
            if unpack(prior,old[i]) != unpack(result,new[i]):
                raise ValueError(f'Protected asset changed: {i}')
        print('Verified UI, dialogue and models', digest(result), 'spare', free, flush=True)
        target = WORK / (NAME+'.z64')
        target.write_bytes(result)
        if images_only:
            return
        for data, suffix in [(source,''),(prior,'-addon')]:
            src, bps, check = tmp/'source.z64', tmp/(NAME+suffix+'.bps'), tmp/'check.z64'
            src.write_bytes(data)
            subprocess.run([flips,'--create','--exact','--bps',src,target,bps], check=True)
            subprocess.run([flips,'--apply',bps,src,check], check=True)
            if check.read_bytes() != result or apply_patch(data,bps.read_bytes()) != result:
                raise ValueError(bps.name)
            print(bps.name,digest(bps.read_bytes()))
            bps.replace(WORK / bps.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ref',type=Path)
    parser.add_argument('flips',type=Path)
    parser.add_argument('--images-only',action='store_true')
    build(**vars(parser.parse_args()))
