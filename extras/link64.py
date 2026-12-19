"""Private OOT3D Link64 bridge for pinned Persian USA 1.2 builds. No donor assets included."""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import crunch64
from ootfa.rom import extract_dma_file as unpack, read_dma_table
from ootfa.checksum import fix_crc6105, verify_crc6105
from ootfa.bps import apply_patch
from remaster.build import digest, end, REVISIONS

ROOT = Path('private')
DMA = 0x7960
DONOR = '1590325087790a792c9232d0188791ae28649f0076b9e5c795e6943b1b375d1e'
DONOR_IMAGE = 'ca68f365136e0083ffae370eb3620b7fda87ddc0c0cc0e25adaa0eab72ace81b'
BASES = {
    'link-field': ('extras/ootfa-us12-field-link.bps',
                   'eb1125ed9bce2879445a35f0f9c1804795686531040bc1f2c690a67b1f5d53e8'),
    'field': ('extras/ootfa-us12-field.bps',
              '85c428025e558d3b5e1dcd8885b409dadfeff7d7e25ee41bbea21a48e0eb2fc6'),
    'remastered': ('remaster/ootfa-us12-remastered.bps',
                   '190e3124a5cb67530eeac13f7eaa6206e432cf66476fd96609fc09a912231d3d'),
    'link-remastered': ('extras/ootfa-us12-remastered-link-addon.bps',
                        '14f822aa19ab7f7b26aec40a50ea9b2dc05f8fe836b3e60114d809dc77a28649'),
}
# Decompressed changes, excluding makerom checksum and physical DMA addresses.
WORDS = {27:169,34:8,120:4,238:2,401:2}
MODELS = (502,503)


def checked(data, expected, label):
    if digest(data)!=expected:
        raise ValueError(f'Unexpected SHA-256 for {label}')
    return data


def offset(file, pos, field, player_data_shift=0, player_code_shift=0):
    """USA 1.0 -> 1.2. Offsets relative to each decompressed file, not ROM."""
    if file==27:
        if 0x69110<=pos<=0x6a810:
            return pos+player_code_shift+(0xcb4 if field else 0xac4)
        if 0xe65a0<=pos<=0xe696c:
            return pos+player_data_shift+(0x4d50 if field else 0x4b50)
        if 0xe6a38<=pos<=0xe6b74:
            return pos+player_data_shift+(0x4d64 if field else 0x4b64)
    elif file==34 and 0x2253c<=pos<=0x22558:
        return pos+0x8c8
    elif file in (120,238,401):
        return pos
    raise ValueError(f'Unmapped word in {file} at {pos:#x}')


def translate(file, original, donor, target, field, player_data_shift=0, player_code_shift=0):
    """Transfer segmented pointers and tunic colors. Keep Rev 2 register allocation."""
    if len(original)!=len(donor) or len(original)%4:
        raise ValueError('Bad donor segment size')
    out=bytearray(target)
    count=0
    for j in range(0,len(original),4):
        if original[j:j+4]==donor[j:j+4]:
            continue
        a,b=(struct.unpack_from('>I',d,j)[0] for d in (original,donor))
        where=offset(file,j,field,player_data_shift,player_code_shift)
        old=struct.unpack_from('>I',target,where)[0]
        if (file==27 and j<0x80000) or file in (120,238):
            # LUI / ADDIU: replace only the immediate. Several Rev 2
            # instructions use a different destination or source register.
            if (a>>26 not in (15,9) or (a^b)&0xffff0000 or (a^old)&0xfc00ffff):
                raise ValueError(f'Instruction mismatch {file} at {where:#x}')
            value=(old&0xffff0000)|(b&0xffff)
        else:
            tunic=file==27 and 0xe6a38<=j<=0xe6a40
            if old!=a or (not tunic and (a>>24!=6 or (b and b>>24!=6))):
                raise ValueError(f'Data mismatch {file} at {where:#x}')
            value=b
        struct.pack_into('>I',out,where,value)
        count+=1
    if count!=WORDS[file]:
        raise ValueError(f'Unexpected edit count in {file}')
    return bytes(out)


def chunk(rom, entry):
    return rom[entry.rom_start:end(entry)]


def transplant(base, clean, donor, field, player_data_shift=0, player_code_shift=0):
    d0,d1,old=(read_dma_table(r,t) for r,t in ((clean,0x7430),(donor,0x7430),(base,DMA)))
    if not len(d0)==len(d1)==len(old)==1510 or not verify_crc6105(base):
        raise ValueError('Invalid DMA or checksum')
    updates={}
    for i in (*WORDS,*MODELS):
        x,y,current=(unpack(r,d[i]) for r,d in ((clean,d0),(donor,d1),(base,old)))
        if i in MODELS:
            if len(x)!=len(y) or len(y)!=len(current):
                raise ValueError('Player object size differs')
            updates[i]=y
        else:
            updates[i]=translate(i,x,y,current,field,player_data_shift,player_code_shift)
    out=bytearray(base)
    cursor=old[min(updates)].rom_start
    for i in range(min(updates),len(old)):
        entry=old[i]
        if entry.is_syms or entry.rom_start!=end(old[i-1]) or end(entry)%16:
            raise ValueError(f'DMA layout {i}')
        payload=chunk(base,entry)
        if i in updates:
            if not entry.is_compressed:
                raise ValueError(i)
            payload=crunch64.yaz0.compress(updates[i])
            payload+=bytes(-len(payload)%16)
        stop=cursor+len(payload)
        if stop>len(base):
            raise ValueError('Not enough trailing ROM padding')
        struct.pack_into('>II',out,DMA+16*i+8,cursor,stop if entry.is_compressed else 0)
        out[cursor:stop]=payload
        cursor=stop
    if any(base[k]!=k%256 for k in range(end(old[-1]),cursor)):
        raise ValueError('Occupied trailing region')
    for k in range(cursor,end(old[-1])):
        out[k]=k%256
    result=fix_crc6105(bytes(out))
    new=read_dma_table(result,DMA)
    if len(new)!=len(old) or len(result)!=len(base) or not verify_crc6105(result):
        raise ValueError('Failed final CRC or length check')
    for i,(a,b) in enumerate(zip(old,new)):
        if (a.vrom_start,a.vrom_end,a.is_compressed,a.is_syms)!=(b.vrom_start,b.vrom_end,b.is_compressed,b.is_syms):
            raise ValueError(f'Virtual layout changed at {i}')
        if i in (0,2) or a.is_syms:
            continue
        if i>=min(updates) and (b.rom_start!=end(new[i-1]) or end(b)%16 or end(b)>len(result)):
            raise ValueError(f'Non-contiguous physical layout at {i}')
        if i in updates:
            ok=unpack(result,b)==updates[i]
        else:
            ok=chunk(base,a)==chunk(result,b)
        if not ok:
            raise ValueError(f'Payload verification failed at {i}')
    return result,len(result)-cursor


def main(args):
    input10=checked((ROOT/'us10.z64').read_bytes(),REVISIONS['10'][1],'USA 1.0')
    input12=checked((ROOT/'us12.z64').read_bytes(),REVISIONS['12'][1],'USA 1.2')
    checked(args.patch.read_bytes(),DONOR,'OOT3D Link64 patch')
    folder=ROOT/'link64'
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        image=tmp/'oot3d.z64'
        subprocess.run([args.flips,'--apply',args.patch,ROOT/'us10.z64',image],check=True)
        donor=checked(image.read_bytes(),DONOR_IMAGE,'donor image')
        patch,expected=BASES[args.base]
        source=input12
        if args.base=='link-remastered':
            source=apply_patch(source,Path(BASES['remastered'][0]).read_bytes())
        base=checked(apply_patch(source,Path(patch).read_bytes()),expected,'Persian base')
        result,left=transplant(base,input10,donor,args.base.endswith('field'))
        tag='ootfa-us12-oot3d-'+args.base
        target=folder/(tag+'.z64')
        if not target.exists() or target.read_bytes()!=result:
            target.write_bytes(result)
        report=dict(base=args.base,input=expected,output=digest(result),free=left,patches={})
        print(tag,report['output'],left,flush=True)
        if args.images_only:
            return
        for data,suffix in [(input12,''),(base,'-addon')]:
            src,bps,output=tmp/'base.z64',tmp/(tag+suffix+'.bps'),tmp/'output.z64'
            src.write_bytes(data)
            subprocess.run([args.flips,'--create','--exact','--bps',src,target,bps],check=True)
            subprocess.run([args.flips,'--apply',bps,src,output],check=True)
            raw=bps.read_bytes()
            if output.read_bytes()!=result or apply_patch(data,raw)!=result:
                raise ValueError(f'Round trip failed for {bps.name}')
            report['patches'][bps.name]=dict(sha256=digest(raw),source=digest(data),size=len(raw))
            bps.replace(folder/bps.name)
        (folder/(tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('patch',type=Path)
    p.add_argument('flips',type=Path)
    p.add_argument('--base',choices=BASES,default='link-field')
    p.add_argument('--images-only',action='store_true')
    main(p.parse_args())
