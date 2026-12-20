// Scope alpha overrides to a single draw. No hidden prompts in danger or scripted scenes.
static s32 Nx_Hud(PlayState* play,Player* p) {
    static u8 idle;
    Input* in=&play->state.input[0];
    if ((!gNx[NX_IDLE] && !gNx[NX_DIM]) || !p || play->gameplayFrames<3 ||
        gSaveContext.gameMode!=GAMEMODE_NORMAL || IS_PAUSED(&play->pauseCtx) ||
        play->msgCtx.msgMode!=MSGMODE_NONE || Play_InCsMode(play) || play->transitionTrigger ||
        play->transitionMode || Health_IsCritical() || gSaveContext.timerState!=TIMER_STATE_OFF ||
        gSaveContext.subTimerState!=SUBTIMER_STATE_OFF || gSaveContext.minigameState ||
        play->shootingGalleryStatus || play->bombchuBowlingStatus || p->rideActor || p->focusActor ||
        p->invincibilityTimer || (p->stateFlags1 & (PLAYER_STATE1_23|PLAYER_STATE1_27))) {
        idle=0;
        return 0;
    }
    if (!gNx[NX_IDLE] || in->cur.button || ABS(in->rel.stick_x)>8 || ABS(in->rel.stick_y)>8 ||
        p->actor.speed!=0.0f || p->meleeWeaponState) idle=0;
    else if (idle<100) idle++;
    return idle>=100 ? 3 : idle>=90 ? 2 : gNx[NX_DIM];
}
#define NX_ALPHA(field,n) do { orig[n]=interfaceCtx->field; if (opacity) interfaceCtx->field=opacity==3 ? 0 : Ootfa_DimAlpha(orig[n],opacity); } while(0)
