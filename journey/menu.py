from pathlib import Path
from atelier.prepare import change

ROOT=Path(__file__).parent

def options(s):
    s=s.replace('HUB_PAGES = 12','HUB_PAGES = 16').replace('HUB_GUIDE = 10','HUB_GUIDE = 14')
    rows=[]
    for i,(name,base,n) in enumerate([
        ('SHOP',0,2),('IDLE',0,2),('HORSE',0,3),('DIM',3,3),('GEAR',0,2),
        ('SEEN',0,2),('GOLD',0,2),('LOG',0,2),('SCALE',6,3),
        ('REPORT',0,2),('HINT',0,2),('DEST',0,2),('SECRET',0,2),
        ('FOG',9,3),('LIGHT',0,2),('ATTACK',0,2),('ROTATE',12,9),('WATER',0,2),('SPACING',21,3)]):
        values='sFaAtValue' if n==2 else 'sFaMode'
        rows.append(f'    HUB_BYTE(sFaNext[{i}], {values}[{base}], gNx[NX_{name}], {n}),')
    s=change(s,'};\nstatic const u8 sHubStart', '\n'.join(rows)+'\n};\nstatic const u8 sHubStart')
    s=change(s,'38,44,sizeof(sHubItems)','38,44,49,54,58,62,sizeof(sHubItems)')
    s=change(s,'void Atelier_Open(void) {',(ROOT/'menu.inc').read_text()+'\nvoid Atelier_Open(void) {\n    sNxDefault = 0;')
    s=change(s,'    if (!press) {','''    sNxDefault = !!(input->cur.button & BTN_CUP);
    if (!sNxDefault) sNxPreview=0;
    if (!press) {''')
    s=change(s,'    if (press & BTN_Z) {','''    if (press & BTN_CRIGHT) {
        Nx_SeekStar();
    } else if (press & BTN_Z) {''')
    s=change(s,'        if (press & (BTN_DDOWN | BTN_DUP)) {','''        s32 k = sHubStart[sHubPage] + *row;
        if (press & BTN_CLEFT) {
            sNxStars[k] ^= 1;
        } else if (press & BTN_CDOWN) {
            const HubSetting* t = &sHubItems[k];
            s32 i;
            if (t->live==&gNx[NX_ROTATE]) Nx_ClearLayout();
            for (i=0;i<t->count && Hub_Value(t)!=Nx_Default(t);i++) Hub_Change(t,0);
        } else if (press & (BTN_DDOWN | BTN_DUP)) {''')
    return s

def draw(s):
    s=s.replace('132/count','120/count').replace('51+step*i','49+step*i').replace('50+step*i','48+step*i')
    s=s.replace('36, 77','36, 72').replace('37, 78','37, 73')
    s=s.replace('i<3; i++','i<4; i++').replace('176-21*i, 188, 12, 3','181-18*i, 191, 11, 2')
    s=s.replace('sFaHubTab','sFaNxTab')
    s=change(s,'        if (i == row) g =', '''        if (page<HUB_GUIDE && sNxStars[sHubStart[page]+i]) {
            g = Ootfa_Box(g, 50, y+step/2-2, 7, 3, 0xFFCA65);
            g = Ootfa_Box(g, 52, y+step/2-4, 3, 7, 0xFFCA65);
        }
        if (i == row) g =''')
    s=change(s,'    g = Hub_Center(g, &sFaHubHelp', '''    if (page<HUB_GUIDE) {
        s32 k=sHubStart[page]+row;
        const HubSetting* item=&sHubItems[k];
        if (sNxDefault && (page==7 || page==11)) {
            const FaLabel* sample=&sFaHelpKey[3];
            s32 width;
            sNxPreview=(sNxPreview+1)%160;
            width=sNxPreview*(FA_ENABLED(FA_FAST_TEXT)?5:2);
            if (width>sample->ink) width=sample->ink;
            gDPSetScissor(g++,G_SC_NON_INTERLACE,196-(width?width:1),169,196,190);
            g=Ootfa_Label(g,sample,196-sample->ink,179,FA_VIEW(FA_INK)?0xFFF9E6:0xB9DCE5);
            gDPSetScissor(g++,G_SC_NON_INTERLACE,0,0,320,240);
            if (gFaRead && width==sample->ink) g=Hub_Center(g,&sFaHelpKey[4],72,179,0xF9CF78);
        } else if (sNxDefault) {
            s32 val=Nx_Default(item);
            const FaLabel* t=item->values ? &item->values[val] :
                &sFaValues[(item->key==2 ? 6 : item->key==3 ? 8 : 11)+val];
            g=Hub_Center(g,&sFaHelpKey[0],213,179,0xFFDA8B);
            g=Hub_Center(g,t,110,179,0x84FFD4);
        } else g=Hub_Center(g,&sFaTip[k],160,179,0xC0EBF7);
    } else {
        s32 key=page==HUB_GUIDE?5:6;
        if (sNxDefault) key=page==HUB_GUIDE?7:8;
        g=Hub_Center(g,&sFaHelpKey[key],160,179,0xC0EBF7);
    }
    g = Hub_Center(g, &sFaHubHelp''')
    return s
