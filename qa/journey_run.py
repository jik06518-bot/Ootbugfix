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
    press(1950,r)
    press(1980,a)
    for at in (2010,2050,2100): press(at,z)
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
    press(3610,r)
    for at in (3650,3700,3750): press(at,up)
    press(3800,a)
    press(3890,start)
    press(3990,'0001')
    press(4090,r)
    press(4190,l)
    press(4290,b)
    press(4530,b)
    press(4640,down)
    press(4700,'0800',54)
    press(4810,a)
    press(5110,a)
    press(5410,a)
    press(6050,start)
    press(6250,l)
    press(6360,'0800')
    press(6490,b)
    press(6620,b)
    press(6710,start)
    press(6990,'3000')
    keys.append('7070 7078 0000 0 70')
    press(7140,up)
    keys.append('7220 7228 0000 70 0')
    press(7320,up)
    press(7450,b)
    path=folder/'journey.txt'
    path.write_text('\n'.join(keys)+'\n')
    return path,('1750,1840,1925,2240,2550,2850,2930,3440,3500,3590,3860,3950,4050,4150,4250,'
                 '4370,4730,5030,6040,6320,6420,6540,6750,7110,7280,7390,7580')


def verify(trace):
    def events(kind):
        return {r['frame']:r for r in trace if r['kind']==kind}
    opts=events('journey')
    assert opts[1860]['values']==[0]*19
    assert opts[3450]['values'][4]==1 and opts[3510]['values'][4]==0
    assert opts[6000]['values']==[1,1,1,1,0,1,1,1,0,1,1,1,1,0,0,0,1,0,0],opts[6000]
    assert events('horse')[6000]['scene']==0x43
    assert [opts[x]['journal'] for x in (6300,6420,6540)]==[0,1,0]
    assert events('flags')[4560]['open']==0
    w=events('wheel')
    assert w[7110]['ticks']==w[7380]['ticks']<w[7560]['ticks']
    assert w[7110]['slots']==w[7560]['slots']
