"""Frame-controlled session, without save or gameplay event injection."""

def script(folder):
    keys=[]
    def press(at,b,n=8):
        keys.append(f'{at} {at+n} {b} 0 0')
    # controller masks from the Mupen input plug-in
    a,b,start,up,down,r,l,z='0080','0040','0010','0008','0004','1000','2000','0020'
    press(1200,start)
    press(1710,up)
    press(1790,a)
    press(1900,'0800',36)  # C up: factory value
    for at in (1980,2040,2100): press(at,z)
    press(2160,a)
    press(2210,'0200')  # C left: bookmark report
    press(2270,down)
    press(2320,a)
    press(2370,down)
    press(2420,a)
    press(2470,down)
    press(2520,a)
    press(2570,l)
    press(2620,a)
    press(2670,down)
    press(2720,a)
    press(2770,down)
    press(2820,a)
    press(2870,'0800',84)
    press(3020,l)
    for i in range(5):
        if i: press(3020+i*90,down)
        press(3060+i*90,a)
    press(3460,'0400')  # reset equipment
    press(3540,'0100')  # jump to favorite
    press(3630,b)
    press(3740,down)
    press(3800,'0800',54)
    press(3910,a)
    press(4210,a)
    press(4510,a)
    press(5150,start)
    press(5350,l)
    press(5460,'0800')
    press(5590,b)
    press(5720,b)
    path=folder/'journey.txt'
    path.write_text('\n'.join(keys)+'\n')
    return path,'1840,1925,2240,2550,2850,2930,3440,3500,3590,3830,4130,5140,5420,5520,5640,5850'


def verify(trace):
    def events(kind):
        return {r['frame']:r for r in trace if r['kind']==kind}
    opts=events('journey')
    assert opts[1860]['values']==[0]*19
    assert opts[3450]['values'][4]==1 and opts[3510]['values'][4]==0
    assert opts[5100]['values']==[1,1,1,1,0,1,1,1,0,1,1,1,1,0,0,0,0,0,0],opts[5100]
    assert events('horse')[5040]['scene']==0x43
    assert [opts[x]['journal'] for x in (5400,5520,5640)]==[0,1,0]
    assert events('flags')[3660]['open']==0
