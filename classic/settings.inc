// Reuse the window and cursor of file select. B and SRAM remain under the
// original FileSelect_UpdateOptionsMenu handler, including the exit rotation.
static Gfx* Classic_Settings(FileSelectState* fs,Gfx* g) {
    s32 i;
    g=Nx_Begin(g);
    for (i=0;i<5;i++) {
        s32 cx=246-43*i;
        if (i==sFaPage) g=Nx_Halo(g,fs,cx-25,41,50,22);
        g=Nx_Text(g,&sFaTabs[i],cx,52,39,i==sFaPage?0xDCFFFF:0xBFD9FF);
    }
    for (i=0;i<5;i++) {
        s32 key=5*sFaPage+i;
        s32 y=80+22*i;
        s32 active=sFaPage!=4 && i==sFaRow;
        const FaLabel* label=&sFaValues[Ootfa_Value(key)];
        g=Nx_Plate(g,fs,143,y,125);
        if (active) g=Nx_Halo(g,fs,49,y-11,94,22);
        g=Nx_Text(g,&sFaRows[key],209,y,108,0xF5F8FF);
        g=Nx_Text(g,label,98,y,80,active?0xD4FFFF:0xA8D1FF);
    }
    for (i=0;i<3;i++) {
        if (sFaPage==4 && i==1) continue;
        g=Nx_Text(g,&sFaFooter[i],236-76*i,212,73,0x64FFFF);
    }
    gDPPipeSync(g++);
    return g;
}
