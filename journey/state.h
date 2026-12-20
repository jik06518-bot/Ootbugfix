#ifndef OOTFA_JOURNEY_H
#define OOTFA_JOURNEY_H
#include "ootfa_settings.h"
#include "gfx.h"
enum {
    NX_SHOP, NX_IDLE, NX_HORSE, NX_DIM, NX_GEAR,
    NX_SEEN, NX_GOLD, NX_LOG, NX_SCALE,
    NX_REPORT, NX_HINT, NX_DEST, NX_SECRET,
    NX_FOG, NX_LIGHT, NX_ATTACK, NX_ROTATE, NX_WATER, NX_SPACING, NX_COUNT
};
extern u8 gNx[NX_COUNT];
extern u8 gNxJournal;
extern u16 gNxSecrets;
void Nx_ClearLayout(void);
void Nx_LogReset(void);
Gfx* Nx_LogDraw(Gfx* gfx);
void Nx_LogInput(u16 press);
u8 Nx_LogMark(void);
#endif
