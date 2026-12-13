"""Generate private build inputs from verified alpha3 and US Rev 2."""
import hashlib
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from ootfa.bps import apply_patch
from ootfa.rom import read_dma_table, extract_dma_file, parse_message_table
from ootfa.messages import decode_message
from ootfa.stream_v6 import decode_stream, encode_stream

tree, ref = (Path(arg).resolve() for arg in sys.argv[1:3])
sys.path.insert(0, str(ref))
from native.oot_v6a2 import prepare as hooks
from native.persian_name_v1 import generate as name1
from native.persian_name_v2 import generate as name2, prepare as names
from native.title_fa_v2 import build as title


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def segment(rom, idx, offset=0x7430):
    return extract_dma_file(rom, read_dma_table(rom, offset)[idx])


def messages(code, bank, offset):
    return {r['id']: bytes.fromhex(r['data_hex']) for r in parse_message_table(code, bank, offset)}


us10 = Path('private/us10.z64').read_bytes()
us12 = Path('private/us12.z64').read_bytes()
check(digest(us12) == '49acd3885f13b0730119b78fb970911cc8aba614fe383368015c21565983368d','USA 1.2')
check(digest(us10) == 'c916ab315fbe82a22169bff13d6b866e9fddc907461eb6b0a227b82acdf5b506','USA 1.0')
alpha = apply_patch(us10,(ref/'patches/ootfa-cluster-v0.8-alpha3/sample.bps').read_bytes())
check(digest(alpha) == '4ebb9c8dd033d00c74814bb56d7fe1ecd0fbc17254ed0c2090230e7e8cb1ae46','alpha3')
code = segment(alpha,27)
fa = messages(code,segment(alpha,22),0x1014dc)
old = messages(segment(us10,27),segment(us10,22),0xfd9ec)
new = messages(segment(us12,27,0x7960),segment(us12,22,0x7960),0xfda5c)
check(old.keys() == new.keys() == fa.keys(),'IDs')
for key in old:
    if old[key] != new[key]:
        def controls(raw):
            return [x for x in decode_message(raw) if x['type'] not in ('text','padding')]
        if controls(old[key]) != controls(new[key]):
            print('Control difference',key)

native = ref/'native/oot_v10_v07_font'
assets = tree/'extracted/ntsc-1.2'
build = tree/'build/ntsc-1.2'
src = tree/'src/code'


def pristine(path):
    return subprocess.check_output(['git','-C',tree,'show',names.PIN+':'+str(path)]).decode()


def dialogue():
    table = list(struct.iter_unpack('>HHBB',code[0x105d10:0x108e90]))
    choices = list(struct.iter_unpack('>HHBB3Bx',code[0x108e90:0x109426]))
    atlas = code[0x109a08:0x10fe08]
    ink = bytes(v for j in range(0,len(atlas),128) for v in hooks.legacy.i4_bounds(atlas[j:j+128]))
    check(ink == code[0x109508:0x109828], 'atlas')
    text = (assets/'text/message_data.h').read_text()
    for ident, length, style, icon in table:
        key = f'0x{ident:04X}'
        wire = fa[key][:length]
        check(encode_stream(decode_stream(wire)) == wire and not any(fa[key][length:]),key)
        text = hooks.replace_english_message(text,key,wire)
    (assets/'text/message_data.h').write_text(text)
    lines = ['#define OOTFA_V6_GLYPH_COUNT 200',
             'typedef struct { u16 textId; u16 rawLength; u8 compact; u8 iconOffset; } OotfaV6Message;',
             'static const OotfaV6Message sOotfaV6Messages[] = {']
    lines += ['{%d,%d,%d,%d},'%row for row in table]
    lines += ['};','typedef struct { u16 textId; u16 rawStart; u8 count; u8 x; u8 y[3]; } OotfaV6Choice;',
              'static const OotfaV6Choice sOotfaV6Choices[] = {']
    lines += ['{%d,%d,%d,%d,{%d,%d,%d}},'%row for row in choices]
    lines += ['};']
    for decl, start, fmt, count in [
        ('u16 sOotfaV8IconGlyph[12]',0x109428,'H',12),
        ('s8 sOotfaV7GlyphRowShift[200]',0x109440,'b',200),
        ('u8 sOotfaV6GlyphInk[200][4]',0x109508,'4B',200),
        ('u8 sOotfaV6NameInk[95][4]',0x109828,'4B',95),
        ('u8 sOotfaV6NameAllowed[95]',0x1099a4,'B',95),
        ('u64 sOotfaV6Atlas[]',0x109a08,'Q',3200)]:
        lines.append('static const '+decl+' = {')
        for i in range(count):
            values = struct.unpack_from('>'+fmt,code,start+i*struct.calcsize('>'+fmt))
            lines.append(('0x%016XULL'%values if fmt=='Q' else
                          '{%d,%d,%d,%d}'%values if fmt=='4B' else str(values[0]))+',')
        lines.append('};')
    (src/'ootfa_v9_data.inc').write_text('\n'.join(lines)+'\n')
    shutil.copy(native/'ootfa_v9_runtime.inc',src)
    patched = hooks.edit_source(pristine('src/code/z_message.c'))
    for tag in ('data','runtime'):
        patched = patched.replace(f'ootfa_v6_{tag}.inc',f'ootfa_v9_{tag}.inc')
    call = 'Message_DrawTextboxIcon(play, &gfx, R_TEXTBOX_END_XPOS, R_TEXTBOX_END_YPOS);'
    check(patched.count(call)==2,'cursor')
    (src/'z_message.c').write_text(patched.replace(call,call.replace('R_TEXTBOX_END_YPOS','OotfaV8_EndIconY(R_TEXTBOX_END_YPOS)')))
    print(len(table),'messages',len(choices),'choices')


def extras():
    import tempfile
    (ref/'private').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ref/'private') as temp:
        frozen, data = Path(temp)/'base', Path(temp)/'data'
        name1.generate(frozen)
        name2.generate(data,frozen)
        font = assets/'assets/textures/nes_font_static/nes_font_static.c'
        marker = '#include "ootfa_name_font_append.inc"'
        if marker not in font.read_text():
            font.write_text(font.read_text()+'\n'+marker+'\n')
        shutil.copy(data/'font_append.inc',font.parent/'ootfa_name_font_append.inc')
        for path, edit in [(names.CHOOSE,names.edit_choose),(names.NAMESET,names.edit_nameset)]:
            (tree/path).write_text(edit(pristine(path)))
        for parent, include in [(src,'message.inc'),(tree/Path(names.CHOOSE).parent,'file_select.inc')]:
            target = parent/'ootfa_name'
            target.mkdir(exist_ok=True)
            for name in ['core.h','core.inc',include]:
                shutil.copy(names.HERE/name,target)
            for name in ['metadata.inc','file_atlas.inc']:
                shutil.copy(data/name,target)
    (tree/title.ACTOR).write_text(title.patch_source(pristine(title.ACTOR)))
    (tree/title.HEADER).write_text(title.patch_header(pristine(title.HEADER)))
    runtime = ''
    base = title.base
    for key,(symbol,w,h,x,y,size) in base.RUNTIME.items():
        image,_ = base.render_text(base.TEXTS[key],w,h,size)
        pixels = base.encode_texture(image,'i8')
        check(pixels in segment(alpha,361),symbol)
        runtime += 'static u64 '+symbol+'[] = {\n'+base.inc_text(pixels)+'};\n'
    (tree/title.ACTOR.parent/'ootfa_title_fa_v1.inc').write_text(runtime)


if __name__ == '__main__':
    dialogue()
    extras()
