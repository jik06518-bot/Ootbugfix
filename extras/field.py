"""Bundle the optional gameplay changes for the pinned US 1.2 Remastered release."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from ootfa.bps import apply_patch
from ootfa.checksum import verify_crc6105
from ootfa.rom import extract_dma_file,read_dma_table
from remaster.build import digest, pack_models, REVISIONS
from remaster.objects import banks
from remaster.map_ink import apply as map_color

COMPILED = '083a6a9292f0e9479f7cca8041459cb8bfb087c24fa03d318aa931121fd28baf'
REM = '190e3124a5cb67530eeac13f7eaa6206e432cf66476fd96609fc09a912231d3d'
NAME = 'ootfa-us12-field'


def images(tree, ref):
    table, expected, _ = REVISIONS['12']
    if subprocess.check_output(['git','-C',tree,'rev-parse','HEAD'],text=True).strip() != '9c488d1fc73b1706eeabaf6cda76798161ca1ede':
        raise ValueError('Unexpected game source revision')
    raw = Path('private/qol/private/ootfa-us12-plus.z64').read_bytes()
    if digest(raw)!=COMPILED or not verify_crc6105(raw):
        raise ValueError('Unexpected compiled image')
    clean = Path('private/us12.z64').read_bytes()
    if digest(clean)!=expected:
        raise ValueError('Expected US 1.2 z64')
    current = apply_patch(clean, Path('remaster/ootfa-us12-remastered.bps').read_bytes())
    if digest(current)!=REM:
        raise ValueError('Expected original Remastered build')
    result, info = pack_models(map_color(raw,table,True),table,tree,ref,False)
    old,new = [read_dma_table(x,table) for x in (current,result)]
    if len(result)!=len(current) or len(new)!=len(old) or not verify_crc6105(result):
        raise ValueError('Size or checksum mismatch')
    protected = {11,12,14,15,16,17,20,22,805,939,940,*range(880,937),*banks(True)}
    for index in protected:
        if extract_dma_file(current,old[index])!=extract_dma_file(result,new[index]):
            raise ValueError(f'Protected asset changed: {index}')
    print('Protected banks',len(protected),'result',info['sha256'],flush=True)
    return clean,current,result


def main(args):
    clean,base,result = images(args.tree,args.ref)
    report = dict(sha256=digest(result),size=len(result),patches={})
    target = Path('private/qol')/(NAME+'.z64')
    target.write_bytes(result)
    if args.images_only:
        return
    with tempfile.TemporaryDirectory(dir='private') as folder:
        folder = Path(folder)
        for source,suffix in [(base,'-addon'),(clean,'')]:
            name = NAME+suffix+'.bps'
            inp, patch, check = folder/'base.z64', folder/name, folder/'verified.z64'
            inp.write_bytes(source)
            subprocess.run([args.flips,'--create','--exact','--bps',inp,target,patch],check=True)
            data = patch.read_bytes()
            subprocess.run([args.flips,'--apply',patch,inp,check],check=True)
            if check.read_bytes()!=result or apply_patch(source,data)!=result:
                raise ValueError(name)
            report['patches'][name]=dict(source=digest(source),sha256=digest(data),size=len(data))
        for name in report['patches']:
            (Path('extras')/name).write_bytes((folder/name).read_bytes())
    Path('extras/field.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('tree','ref','flips'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--images-only',action='store_true')
    main(parser.parse_args())
