"""Visit every Extras tab before loading a file, then open the in-game cheat box."""
import re


def script(folder,env,linker):
    for key,symbol in [('TUNE','gOotfaTune'),('VIEW','gOotfaView'),('ASSIST','gFaAssist'),
                       ('BLADE','gFaBlade'),('PAGE_SPEED','gFaPageSpeed'),('READER','gFaRead')]:
        env['QA_'+key]=re.search(r'0x([0-9a-f]+) +'+symbol+r'\b',linker)[1]
    env['QA_SWORD_OFFSET']='21fec'
    codes={'start':'0010','a':'0080','b':'0040','up':'0008','down':'0004','l':'2000','r':'1000','z':'0020'}
    keys=[]
    def press(at,key):
        keys.append(f'{at} {at+8} {codes[key]} 0 0')
    press(1200,'start')
    press(1710,'up')
    press(1790,'a')
    shots=[1840]
    for i,actions in enumerate(['up a','down a','a','a','a','a','a','up a up a','up a','up a','','']):
        start=1900+i*180
        if i: press(start,'r')
        for j,key in enumerate(actions.split()):
            press(start+30*(j+1),key)
        shots.append(start+150)
    for at,key in [(4080,'z'),(4160,'b'),(4230,'down'),(4310,'a'),(4620,'a'),(4930,'a'),
                   (5500,'start'),(5700,'l'),(5860,'a'),(6000,'b')]:
        press(at,key)
    path=folder/'hub.txt'
    path.write_text('\n'.join(keys)+'\n')
    shots.extend([4120,4200,5440,5810,5930,6090])
    return path,','.join(map(str,shots))


def verify(trace):
    def events(kind):
        return {r['frame']:r for r in trace if r['kind']==kind}
    flags=events('flags')
    assert flags[1830]['open']==1 and flags[1830]['cheats']==0
    assert flags[2460]['cheats']==1 and flags[2610]['cheats']==17
    assert flags[4110]['open']==1 and flags[4200]['open']==0
    assert flags[5430]['cheats']==17 and flags[5940]['cheats']==16
    assert events('horse')[5400]['scene']==0x43
    assert events('camera')[5430]['view']==25
    assert events('tuning')[5430]['values']==[1,0,0,0,1,0]
    assert events('assist')[5430]['values']==[1,1,0,0,0,1]
    assert events('atelier')[5430]['values']==[0,0,0,0,0,1,1,0,0,0]
    assert events('polish')[5430]['opts']==[1,1,1]
    assert events('polish')[5430]['color']==0x54C9FFFF
    assert not any(e['error'] for e in events('atelier').values())
