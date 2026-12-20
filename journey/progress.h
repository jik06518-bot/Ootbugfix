// Fixed objectives only. Never infer an event timestamp from inventory order.
static s32 Nx_Goal(u32 q, s32 child) {
    if (!(q & (1<<18))) return 10;
    if (!(q & (1<<12))) return 5;
    if (!(q & (1<<19))) return 7;
    if (!(q & (1<<20))) return 11;
    if (child || !(q & (1<<5))) return 5;
    if (!(q & 1)) return 9;
    if (!(q & 2)) return 7;
    if (!(q & 4)) return 3;
    if (!(q & 16)) return 8;
    if (!(q & 8)) return 1;
    return 5;
}
