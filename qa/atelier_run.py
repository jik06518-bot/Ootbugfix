"""Frame-scripted checks of the private USA 1.2 wardrobe build."""
import re
import struct


def inputs(folder, env, linker, model):
    for key, symbol in [('ATELIER','gAt'), ('SLOTS','gAtPad'), ('PROFILE','gAtPrevious'),
                        ('MUTED','gAtMuted'), ('SPRINT','gAtSprint'), ('ERROR','gAtError')]:
        env['QA_'+key] = re.search(r'0x([0-9a-f]+) +'+symbol+r'\b', linker)[1]
    env['QA_WHEEL']='1'
    keys=[]
    def press(start, button, x=0, y=0, length=10):
        keys.append(f'{start} {start+length} {button} {x} {y}')
    if model:
        press(320,'2000')
        for i in range(model):
            press(380+30*i,'0080')
        for i in range(4):
            press(540+60*i,'0004')
            if i!=0: press(570+60*i,'0080')
        press(800,'1000')
        for i in range(5):
            press(845+60*i,'0080')
            if i<4: press(875+60*i,'0004')
        press(1160,'1000')
        press(1240,'1000')
        press(1320,'0040')
    t=1400 if model else 600
    press(t,'0010')
    press(t+500,'0080')
    press(t+800,'0080')
    press(t+1100,'0080')
    press(t+1660,'3000')
    if model:
        press(t+1750,'0000',70)
        press(t+1810,'1000')
        press(t+1870,'1000')
        press(t+1940,'0000',0,70)
        press(t+2020,'0002')
        press(t+2100,'0080')
        press(t+2190,'0008')
        press(t+2260,'0008')
        press(t+2350,'2000',length=3)
        press(t+2490,'2000',0,45,60)
        press(t+2680,'0002',length=14)
    shots=[280,510,775,1135,1210,1290] if model else [490]
    shots+=[t+i for i in (380,470,650,1450,1610,1780)]
    if model: shots+=[t+i for i in (1840,2070,2160,2220,2290,2361,2380,2590,2750)]
    script=folder/'wardrobe.txt'
    script.write_text('\n'.join(keys)+'\n')
    return script,','.join(map(str,shots))


def verify(trace, model, child):
    def rows(kind): return {e['frame']:e for e in trace if e['kind']==kind}
    state=rows('atelier')
    slots=rows('wheel')
    assert state[270]['values']==[0]*10
    assert not any(s['error'] for s in state.values())
    assert any(x['age']==int(child) and x['scene']==(52 if child else 67)
               for f,x in rows('horse').items() if f>1900)
    if not model:
        assert state[2340]['values']==[0]*10 and state[2340]['model']==0
        assert slots[2340]['ticks']>slots[2280]['ticks']
        return
    assert state[3000]['values']==[model,0,1,1,1,1,1,1,1,1]
    assert state[3000]['model']==model
    assert len({slots[f]['ticks'] for f in range(3120,3481,30)})==1
    assert slots[3540]['buttons']==slots[3030]['buttons']
    assert slots[3540]['slots']==slots[3030]['slots']
    assert state[3540]['pad']==[19,0,0]
    assert state[3630]['mute']==1 and state[3690]['mute']==0
    assert any(state[f]['run'] for f in (3900,3930))
    values=[struct.unpack('>f',struct.pack('>I',r['player_xyz_bits'][1]))[0]
            for f,r in rows('observation').items() if 3730<=f<3790]
    assert max(values)-min(values)>5,values
    assert any(x['held_action']==30 for f,x in rows('observation').items() if f>4070)
