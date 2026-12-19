"""Check selectable model banks and texture masks on the final private image."""
import itertools
from pathlib import Path
import struct
import subprocess
import tempfile

import crunch64
from .pack import WORK, NAME, BASE, DIRECTORIES, DMA, read_dma_table, unpack, verify_crc6105
from .surfaces import TILES


def bank_checks(rom):
    table = read_dma_table(rom, DMA)
    assert verify_crc6105(rom) and len(table)==1510
    text = unpack(rom,table[27])
    pages=[]
    end=BASE+DIRECTORIES*4096
    for i in range(DIRECTORIES):
        page=rom[BASE+i*4096:BASE+(i+1)*4096]
        tag,n,m,check=struct.unpack_from('>4I',page)
        assert (tag,n,m)==(0x41543100+i,6 if i<5 else 7 if i<7 else 4,{3:169,4:123}.get(i,0))
        h=0
        for v, in struct.iter_unpack('>I',page[16:]):
            h=(h*33+v)&0xffffffff
        assert h==check
        records=list(struct.iter_unpack('>3I',page[16:16+12*(n+m)]))
        assert len({r[0] for r in records})==len(records)
        files={}
        for k,a,b in records[:n]:
            assert 0x100000<=a<b<=len(rom) and not (a%16 or b%16)
            original=unpack(rom,table[k])
            actual=bytes(crunch64.yaz0.decompress(rom[a:b]))
            assert len(actual)==len(original)
            if actual!=original:
                assert a==end
                end=b
            else:
                assert a==table[k].rom_start and b==table[k].rom_end
            files[k]=(a,b)
            if i==8:
                allowed=bytearray(len(actual))
                for starts in TILES[k].values():
                    for start in starts:
                        allowed[start:start+2048]=bytes([1])*2048
                for pos,(x,y) in enumerate(zip(original,actual)):
                    if x!=y: assert allowed[pos] and (pos%2==0 or not ((x^y)&1))
        for addr,old,new in records[n:]:
            assert 0x80070000<=addr<0x80120000 and addr%4==0
            assert struct.unpack_from('>I',text,addr-0x800116e0)[0]==old
            if addr<0x80090000: assert old>>16==new>>16
        pages.append((files,records[n:]))
    assert not any(rom[end:])
    assert len({tuple(a[k] for k in (502,503)) for a,b in pages[:5]})==5
    for group in (pages[:5],pages[5:7],pages[7:]):
        assert all(p[0].keys()==group[0][0].keys() for p in group)
    for current,nxt in itertools.product(range(5),repeat=2):
        live={k:v for k,o,v in pages[current][1]}
        for k,old,val in pages[current][1]:
            assert live[k]==val
            live[k]=old
        for k,old,val in pages[nxt][1]:
            assert live.get(k,old)==old
            live[k]=val
    print('5 profiles, 25 model changes, 4 locations, 15 texture rectangles, CRC and DMA lengths OK')


def bottle_tests():
    code = r'''
#include <assert.h>
typedef int s32;
typedef unsigned char u8;
enum { SLOT_BOTTLE_1=18, SLOT_BOTTLE_4=21, ITEM_BOTTLE_MILK_FULL=26,
       ITEM_BOTTLE_MILK_HALF=31, ITEM_BOTTLE_EMPTY=20, PAUSE_ITEM=0, BTN_ENABLED=0 };
struct {struct {struct {struct {u8 items[24];} inventory;
                        struct {u8 buttonItems[4], cButtonSlots[3];} equips;
                } info;} save; u8 buttonStatus[4];} gSaveContext;
typedef struct {struct {u8 cursorItem[1];} pauseCtx;} Play;
int updates;
void Interface_LoadItemIcon1(Play* p, int i){assert(i>=1&&i<=3);updates++;}
void replace(Play* play,u8 item,u8 button){
''' + Path(__file__).with_name('bottle.inc').read_text() + r'''
    assert(0);
}
int main(void) {
    Play p={0};
    for(int n=0;n<4;n++){
        for(int j=18;j<22;j++) gSaveContext.save.info.inventory.items[j]=ITEM_BOTTLE_MILK_FULL;
        for(int j=0;j<3;j++) gSaveContext.save.info.equips.cButtonSlots[j]=18+j;
        gSaveContext.save.info.equips.buttonItems[0]=60;
        updates=0;
        replace(&p,ITEM_BOTTLE_EMPTY,4+n);
        assert(updates==(n<3));
        for(int j=18;j<22;j++) assert(gSaveContext.save.info.inventory.items[j]==
            (j==18+n?ITEM_BOTTLE_MILK_HALF:ITEM_BOTTLE_MILK_FULL));
        replace(&p,ITEM_BOTTLE_EMPTY,4+n);
        assert(gSaveContext.save.info.inventory.items[18+n]==ITEM_BOTTLE_EMPTY);
        assert(gSaveContext.save.info.equips.buttonItems[0]==60);
        if(n<3) assert(gSaveContext.save.info.equips.buttonItems[n+1]==ITEM_BOTTLE_EMPTY);
    }
    replace(&p,ITEM_BOTTLE_EMPTY,8);
    replace(&p,ITEM_BOTTLE_EMPTY,255);
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'bottle'
        subprocess.run(['cc','-xc','-std=c99','-fsanitize=undefined,bounds','-fno-sanitize-recover=all',
                        '-','-o',exe],input=code,text=True,check=True)
        subprocess.run([exe],check=True)
    print('All 4 bottle slots, half milk, C mirrors and invalid buttons OK')


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions are required')
    bottle_tests()
    bank_checks((WORK/(NAME+'.z64')).read_bytes())
