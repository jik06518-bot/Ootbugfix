"""Install alpha3 UI in a private copy and check the compressed result."""
import re
from port import (Path, tree, build, subprocess, check, digest, segment, messages,
                  read_dma_table, alpha, code, us12, us10, fa, sys, apply_patch)
from ootfa.checksum import verify_crc6105

offset = 0x7960
raw = bytearray((build/'oot-ntsc-1.2.z64').read_bytes())
dma = read_dma_table(raw,offset)
ui = [11,12,14,15,16,17,805,*range(880,937),939,940]
for i in ui:
    # Entire textures are replaced, including the localized Keaton Mask label.
    original = segment(us12,i,offset)
    translated = segment(alpha,i)
    check(segment(raw,i,offset)==original and len(original)==len(translated),i)
    if i == 15:
        before = segment(us10,i)
        check(before[:0x27c00]==original[:0x27c00] and before[0x28000:]==original[0x28000:],i)
    else:
        check(segment(us10,i)==original,i)
    entry = dma[i]
    check(not entry.is_compressed,i)
    raw[entry.rom_start:entry.rom_start+entry.size] = translated
private = Path('private').resolve()
source = private/'with-ui.z64'
target = private/'ootfa-us12.z64'
source.write_bytes(raw)
subprocess.run([sys.executable,'tools/compress.py','--in',source,'--out',target,
                '--dmadata-start','0x7960','--compress',(build/'compress_ranges.txt').read_text().strip(),
                '--threads','4','--format','yaz0','--pad-to','0x10000','--fill-padding-bytes'],
               cwd=tree,check=True)
subprocess.run([sys.executable,'-m','ipl3checksum','sum','--cic','6105','--update',target],check=True)
rom = target.read_bytes()
check(rom[59:64]==b'CZLE\x02' and verify_crc6105(rom),'header or checksum')
for i in ui:
    check(segment(rom,i,offset)==segment(alpha,i),i)
check(segment(rom,20,offset)==segment(alpha,21),'name atlas')
bank = segment(rom,22,offset)
actual = segment(rom,27,offset)
link = (build/'oot-ntsc-1.2.map').read_text()
def addr(name):
    return int(re.search(r'0x([a-f0-9]+)\s+'+name+r'\b',link)[1],16)
check(messages(actual,bank,addr('sNesMessageEntryTable')-addr('_codeSegmentStart'))==fa,'dialogue')
check(actual.count(code[0x105d10:0x10fe08])==1,'native tables')
print('verified',len(ui),'UI segments, dialogue, font, CRC',digest(rom),len(rom))
if len(sys.argv)>3:
    patch = Path('ootfa-us12-alpha3.bps')
    subprocess.run([sys.argv[3],'--create','--exact','--bps','private/us12.z64',target,patch],check=True)
    check(apply_patch(us12,patch.read_bytes())==rom,'BPS round trip')
    print('BPS SHA256',digest(patch.read_bytes()))
