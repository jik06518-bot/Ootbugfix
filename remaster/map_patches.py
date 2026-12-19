"""Generate small brown-map add-ons for already translated images."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from ootfa.bps import apply_patch
from .build import digest, REVISIONS
from . import map_ink

BASE12 = '16777f786f04386f42cfba9c83623bf282aad9d9e1a8078d674521e34dcb0e85'


def generate(version, edition, ref, flips):
    root, dest = Path('private'), Path('remaster')
    table, original, expected = REVISIONS[version]
    clean = root/f'us{version}.z64'
    if digest(clean.read_bytes()) != original:
        raise ValueError(f'Wrong original ROM {clean}')
    if version == '10':
        source = ref/'patches/ootfa-cluster-v0.8-alpha3/sample.bps'
    else:
        source = Path(f'ootfa-us12-{edition}.bps')
        if edition == 'alpha3':
            expected = BASE12
    before = apply_patch(clean.read_bytes(),source.read_bytes())
    if digest(before) != expected:
        raise ValueError(f'Unexpected translated image from {source}')
    after = map_ink.apply(before,table,edition == 'plus')
    tag = f'ootfa-us{version}-{edition}-map'
    target = root/(tag+'.z64')
    target.write_bytes(after)
    report = dict(persian=expected, original=original, sha256=digest(after), patches={})
    with tempfile.TemporaryDirectory(dir=root) as work:
        fa = Path(work)/'fa.z64'
        fa.write_bytes(before)
        inputs = [(fa, '-addon')]
        if edition == 'plus':
            inputs.append((clean,''))
        for image, suffix in inputs:
            name = tag+suffix+'.bps'
            tmp = Path(work)/name
            subprocess.run([flips,'--create','--exact','--bps',image,target,tmp],check=True)
            data = tmp.read_bytes()
            if apply_patch(image.read_bytes(),data) != after:
                raise ValueError(f'BPS round trip failed for {name}')
            report['patches'][name] = dict(size=len(data), sha256=digest(data))
            (dest/name).write_bytes(data)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ref',type=Path)
    parser.add_argument('flips',type=Path)
    args = parser.parse_args()
    reports = {f'us{v}-{e}':generate(v,e,args.ref,args.flips)
               for v,e in [('10','alpha3'),('12','alpha3'),('12','plus')]}
    Path('remaster/map.json').write_text(json.dumps(reports,indent=2)+'\n')
