"""Scene transitions and controller checks for the private USA 1.2 Polish build."""
import re

AREAS={'field':(0xCD,0x51),'village':(0xDB,0x52),'forest':(0xEE,0x55),'ranch':(0x157,0x63)}
# First held sword color command, in the age-specific object selected at load.
SWORD=((0x21fe8,0x14168),)*3 + ((0xf120,0x2a208),(0xf9e0,0x14168))


def delay(linker):
    # File select needs an extra menu visit. Keep 30/120/600 frame sampling in phase.
    return 600 if ' Atelier_Open' in linker else 0


def script(folder,env,linker,model,child,area):
    def addr(symbol): return re.search(r'0x([0-9a-f]+) +'+symbol+r'\b',linker)[1]
    for key,symbol in [('ATELIER','gAt'),('SLOTS','gAtPad'),('PROFILE','gAtPrevious'),('MUTED','gAtMuted'),
                       ('SPRINT','gAtSprint'),('ERROR','gAtError'),('BLADE','gFaBlade'),
                       ('PAGE_SPEED','gFaPageSpeed'),('READER','gFaRead')]:
        env['QA_'+key]=addr(symbol)
    env['QA_SWORD_OFFSET']=format(SWORD[model][int(child)]+4,'x')
    env['QA_WHEEL']='1'
    keys=[]
    offset=0
    def press(at,b,x=0,y=0):
        at += offset
        keys.append(f'{at} {at+8} {b} {x} {y}')
    extras = delay(linker)
    if extras:
        press(1200,'0010')   # title -> file select
        press(1710,'0008')  # wrap from File 1 to Extras
        press(1760,'0080')
        commands = ['0080']*model + ['0004']*4 + ['0080','1000','0080','0004','0080','0040','0004']
        for i,button in enumerate(commands):
            press(1800+24*i,button)
    else:
        press(320,'2000')
        for i in range(model): press(380+30*i,'0080')
        for i in range(4): press(540+45*i,'0004')
        press(740,'0080')
        press(800,'1000')
        press(845,'0080')
        press(890,'0004')
        press(935,'0080')
        press(1030,'0040')
        press(1100,'0010')
    offset = extras
    for i in (1600,1900,2200): press(i,'0080')
    shots=[1250 if extras else 755,2450,2670]
    if area:
        shots.extend([3520,3830,4170])
    else:
        for at,button in [(2780,'0010'),(2950,'2000'),(3040,'0100'),(3110,'0080'),(3160,'0004'),
                          (3210,'0080'),(3260,'0080'),(3310,'0004'),(3360,'0080'),(3440,'0040'),
                          (3530,'1000'),(3640,'0010'),(3880,'0040'),(4140,'3000')]:
            press(at,button)
        press(4210,'0000',70)
        press(4280,'1000')
        press(4350,'0000',-70)  # age-restricted boomerang or hookshot
        press(4430,'1000')
        press(4500,'0000',0,70)
        press(4560,'0002')
        press(4610,'0080')
        press(4700,'3000')
        press(4780,'0020')
        press(4950,'3000')
        press(5010,'0400')  # C-down
        press(5070,'0800')  # clear
        press(5130,'0080')
        press(5250,'3000')
        press(5340,'0020')  # Z undo
        shots.extend([3020,3080,3410,3500,3590,3920,4020,4250,4390,4590,4750,4910,5190,5290,5430])
    path=folder/'polish.txt'
    path.write_text('\n'.join(keys)+'\n')
    return path,','.join((str(t+offset) for t in shots))


def verify(trace,model,child,area,offset=0):
    def rows(kind):return {e['frame']-offset:e for e in trace if e['kind']==kind}
    settings=rows('atelier')
    assert settings[2670]['model']==model and settings[2670]['values'][4:7]==[1,1,1]
    assert all(not e['error'] for e in settings.values())
    assert any(e['age']==int(child) and f>=2400 for f,e in rows('horse').items())
    live=rows('polish')
    original=0xbfe7ffff if model==4 and not child else 0xffffffff
    assert live[2670]['opts']==[0,0,0] and live[2670]['color']==original,live[2670]
    if area:
        entry,scene=AREAS[area]
        assert [e['entrance'] for e in trace if e['kind']=='injected_scene_transition']==[entry]
        # Observations are emitted on changes and every 600 frames.
        observed=rows('observation')
        last=observed[max(observed)]
        assert last['frame']>=3600+offset and rows('horse')[4080]['scene']==scene
        assert last['scene']==scene and last['transition']==0, last
        assert live[4020]['color']==original,live[4020]
        return
    assert live[3410]['opts']==[1,2,1],live[3410]
    assert live[3500]['page']!=live[3590]['page']
    assert live[4020]['color']==0x54c9ffff,live[4020]
    assert settings[4650]['pad']==[19,0,0]
    assert settings[4890]['pad']==[0,0,0]
    wheel=rows('wheel')
    for key in ('slots','buttons'):
        assert wheel[4380][key]==wheel[4650][key]==wheel[4890][key]
    before,cleared,restored=(wheel[f] for f in (4890,5190,5400))
    for key in ('slots','buttons'):
        assert cleared[key] == (before[key] | 0xff00), cleared
        assert restored[key] == before[key], restored
    assert settings[5400]['pad']==[0,0,0]
