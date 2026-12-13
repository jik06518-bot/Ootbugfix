"""Install alpha3 UI in a private copy and check the compressed result."""
import re
import struct
from port import (Path, tree, ref, build, subprocess, check, digest, segment, messages,
                  read_dma_table, alpha, code, us12, us10, fa, sys, apply_patch)
from ootfa.checksum import verify_crc6105

plus = '--plus' in sys.argv[3:]
if plus:
    from plus_assets import ui as localize, digits, font_path, hint, DIGIT_BOUNDS
    from enable_plus import patch_tree
    patch_tree(tree, ref, reverse=True)

def texture(index):
    data = segment(alpha,index)
    return localize(index,data,ref) if plus else data

offset = 0x7960
raw = bytearray((build/'oot-ntsc-1.2.z64').read_bytes())
dma = read_dma_table(raw,offset)
ui = [11,12,14,15,16,17,805,*range(880,937),939,940]
for i in ui:
    # Entire textures are replaced, including the localized Keaton Mask label.
    original = segment(us12,i,offset)
    translated = texture(i)
    check(segment(raw,i,offset)==original and len(original)==len(translated),i)
    if i == 15:
        before = segment(us10,i)
        check(before[:0x27c00]==original[:0x27c00] and before[0x28000:]==original[0x28000:],i)
    else:
        check(segment(us10,i)==original,i)
    entry = dma[i]
    check(not entry.is_compressed,i)
    raw[entry.rom_start:entry.rom_start+entry.size] = translated
name_font = segment(alpha,21)
if plus:
    # 2112 messages (6 bytes), 143 choices (10 bytes), ten pad bytes, 200 glyphs.
    page = code[0x105d10:0x109426].ljust(0x3720, b'\0') + code[0x109a08:0x10fe08]
    check(len(page) == 0x9b20 and len(page) <= 320*128, 'font page capacity')
    check(not dma[20].is_compressed, 'font must be DMA-addressable')
    marker = bytes.fromhex('fa12000000000001').ljust(len(page), b'\0')
    check(segment(raw,20,offset) == name_font + marker, 'resident font storage')
    at = dma[20].rom_start + len(name_font)
    raw[at:at+len(page)] = page
    name_font += page
private = Path('private').resolve()
source = private/('with-ui-plus.z64' if plus else 'with-ui.z64')
target = private/('ootfa-us12-plus.z64' if plus else 'ootfa-us12.z64')
source.write_bytes(raw)
subprocess.run([sys.executable,'tools/compress.py','--in',source,'--out',target,
                '--dmadata-start','0x7960','--compress',(build/'compress_ranges.txt').read_text().strip(),
                '--threads','4','--format','yaz0','--pad-to','0x10000','--fill-padding-bytes'],
               cwd=tree,check=True)
subprocess.run([sys.executable,'-m','ipl3checksum','sum','--cic','6105','--update',target],check=True)
rom = target.read_bytes()
check(rom[59:64]==b'CZLE\x02' and verify_crc6105(rom),'header or checksum')
for i in ui:
    check(segment(rom,i,offset)==texture(i),i)
check(segment(rom,20,offset)==name_font,'name atlas')
bank = segment(rom,22,offset)
actual = segment(rom,27,offset)
link = (build/'oot-ntsc-1.2.map').read_text()
def addr(name):
    return int(re.search(r'0x([a-f0-9]+)\s+'+name+r'\b',link)[1],16)
check(messages(actual,bank,addr('sNesMessageEntryTable')-addr('_codeSegmentStart'))==fa,'dialogue')
metrics = code[0x109428:0x109a08] if plus else code[0x105d10:0x10fe08]
check(actual.count(metrics)==1,'native tables')
if plus:
    ids = [row[0] for row in struct.iter_unpack('>HHBB',code[0x105d10:0x108e90])]
    check(ids == sorted(set(ids)) and len(ids) == 2112,'binary search ordering')
    check(bytes(v for box in DIGIT_BOUNDS for v in box) == code[0x109868:0x109890], 'digit bounds')
    check(digits(font_path(ref)) in actual,'Persian number cells')
    check(hint(font_path(ref),True) in segment(rom,32,offset),'keyboard hint')
    check(bank == segment(alpha,22),'exact alpha3 dialogue bank')
print('verified',len(ui),'UI segments, dialogue, font, CRC',digest(rom),len(rom))
if len(sys.argv)>3 and sys.argv[3] != '--plus':
    patch = Path('ootfa-us12-plus.bps' if plus else 'ootfa-us12-alpha3.bps')
    subprocess.run([sys.argv[3],'--create','--exact','--bps','private/us12.z64',target,patch],check=True)
    check(apply_patch(us12,patch.read_bytes())==rom,'BPS round trip')
    print('BPS SHA256',digest(patch.read_bytes()))
