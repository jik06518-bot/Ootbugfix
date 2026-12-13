/* Included after the actual renderer by runtime.py. No ROM bytes in this file. */
int main(void) {
    PlayState play = {0};
    MessageContext* msg = &play.msgCtx;
    Gfx* gfx = NULL;
    int i, row, next = 0;
    gSaveContext.language = LANGUAGE_ENG;
    for (i = 0; i <= 65535; ++i) {
        int expected = -1;
        if (next < ARRAY_COUNT(sOotfaV6Messages) && sOotfaV6Messages[next].textId == i)
            expected = next++;
        assert(OotfaV6_FindBoundMessage(i) == expected);
        if (expected >= 0) {
            msg->textId = i;
            OotfaV6_BeginDecode(&play);
            assert(sOotfaV6Active && !sOotfaV6DecodeError);
            assert(sOotfaV6RawLength == sOotfaV6Messages[expected].rawLength);
        }
    }
    assert(next == 2112 && ARRAY_COUNT(sOotfaV6Choices) == 143);
    for (i = 0; i < ARRAY_COUNT(sOotfaV6Choices); i++) {
        const OotfaV6Choice* c = &sOotfaV6Choices[i];
        msg->textId = c->textId;
        msg->msgBufPos = c->rawStart;
        OotfaV6_BeginDecode(&play);
        for (row = 0; row < c->count; row++) {
            msg->choiceIndex = row;
            assert(OotfaV6_ChoiceCursor(&play,c->count));
            assert(msg->textPosX == 40 + c->x);
            assert(msg->textPosY == OotfaV6_TopInset() + c->y[row]);
        }
        msg->choiceIndex = c->count;
        assert(!OotfaV6_ChoiceCursor(&play,c->count));
    }
    for (i = 0; i < 10; ++i) {
        u8 wire[] = {3,2,7,100,16,50,MESSAGE_TIME,MESSAGE_END};
        msg->textId = 1;
        msg->msgBufPos = 0;
        OotfaV6_BeginDecode(&play);
        assert(!sOotfaRunLimit && OotfaV6_Shift(20,16,-1) == 20);
        memcpy(msg->font.msgBuf,wire,sizeof(wire));
        assert(OotfaV6_DecodeEscape(msg,0,0) == 2);
        assert(sOotfaRunLimit == 8);
        msg->msgBufDecoded[0] = '0'+i;
        sOotfaV6NameStart = 0;
        sOotfaV6PendingSlots = 5;
        assert(OotfaV6_EndRun(msg,1,1));
        assert(OotfaV6_Shift(20,16,-1) == 70-sOotfaV6Runs[7].actual);
        assert(OotfaV6_Shift(20,32,-1) == 20);
        last = NULL;
        assert(OotfaV6_DrawPosition(&play,0,0,&gfx) == 2);
        assert(last == (u8*)sOotfaDigits + i*128 && !sOotfaV6DecodeError);
        sOotfaV6Runs[7].opcode = MESSAGE_NAME;
        assert(OotfaV6_DrawPosition(&play,0,0,&gfx) == 2);
        assert(last == msg->font.charTexBuf);
    }
    puts("65536 lookups, 2112 headers, 143 choices, sparse RTL anchors and 10 digit cells OK");
    return 0;
}
