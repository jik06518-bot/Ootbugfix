#ifndef OOTFA_CONTROLS_H
#define OOTFA_CONTROLS_H
#include "ultra64.h"
#include "controller.h"

/* A single direction has priority. Opposing presses on one axis cancel.
 * Only menu-local values change, never the controller state used by Link. */
static s8 Ootfa_Axis(s8 stick, u16 buttons, u16 negative, u16 positive) {
    u16 directions = buttons & (negative | positive);
    if (directions == 0) return stick;
    if (directions == positive) return 60;
    if (directions == negative) return -60;
    return 0;
}

#define FA_LEFT_RIGHT(input, state) Ootfa_Axis((input)->rel.stick_x, (input)->state.button, BTN_DLEFT, BTN_DRIGHT)
#define FA_UP_DOWN(input, state) Ootfa_Axis((input)->rel.stick_y, (input)->state.button, BTN_DDOWN, BTN_DUP)
#endif
