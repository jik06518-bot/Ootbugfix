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
    return change(s,'    if (press & (BTN_B | BTN_START)) {','''    if (sNxShelf) {
        Nx_ChooseBadge(press);
        return;
    }
    if (press & BTN_START) {
        sNxShelf=1;
        SFX_PLAY_CENTERED(NA_SE_SY_FSEL_CURSOR);
        return;
    }
    if (press & BTN_B) {''')

def draw(s):
    return s[:s.index('Gfx* Atelier_Draw(')]+(ROOT/'window.inc').read_text()
