// Limit the reader to ordinary, player-paced dialogue. Fades, scripts,
// timed pages, ocarina prompts and choices retain the original input rules.
static s32 Fa_Reading(PlayState* play) {
    MessageContext* msg = &play->msgCtx;
    return gFaRead && gSaveContext.gameMode==GAMEMODE_NORMAL &&
           play->csCtx.state==CS_STATE_IDLE && !play->transitionTrigger && !play->transitionMode &&
           !play->shootingGalleryStatus && !play->bombchuBowlingStatus &&
           gSaveContext.minigameState!=1 && !sTextIsCredits &&
           msg->textBoxType<=TEXTBOX_TYPE_BLUE &&
           (msg->textboxEndType==TEXTBOX_ENDTYPE_DEFAULT || msg->textboxEndType==TEXTBOX_ENDTYPE_HAS_NEXT) &&
           (msg->msgMode==MSGMODE_TEXT_DISPLAYING || msg->msgMode==MSGMODE_TEXT_AWAIT_INPUT || msg->msgMode==MSGMODE_TEXT_AWAIT_NEXT ||
            msg->msgMode==MSGMODE_TEXT_DONE);
}
