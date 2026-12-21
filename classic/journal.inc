// Newest first, from the right. Never replay a message to browse its markers.
s32 Classic_LogCell(s32 i) {
    if (i<0 || i>=sNxUsed) return 0;
    return 1 | (sNxIndex==i?2:0) | (sNxLog[sNxOrder[i]].pin?4:0);
}

static void Classic_LogMove(u16 press) {
    s32 i, index=sNxIndex;
    if (press & BTN_Z) {
        sNxIndex=0;
    } else if (press & (BTN_DUP | BTN_DDOWN)) {
        for (i=0;i<sNxUsed;i++) {
            index=(index+((press & BTN_DUP)?sNxUsed-1:1))%sNxUsed;
            if (sNxLog[sNxOrder[index]].pin) {
                sNxIndex=index;
                break;
            }
        }
    }
}
