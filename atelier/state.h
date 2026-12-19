// Session settings live outside the save header. Graphics are committed only at file load.
enum { AT_MODEL, AT_TUNIC, AT_TRAIL, AT_CAST, AT_FOREST, AT_WHEEL, AT_PAD, AT_CHEATS, AT_RUN, AT_JUMP, AT_COUNT };
extern u8 gAt[AT_COUNT];
extern u8 gAtOpen, gAtMuted, gAtSprint, gAtJump, gAtPad[3], gAtError;
extern u8 gAtPrevious;
