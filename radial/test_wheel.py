"""Check the actual selection and input functions with no ROM or save."""
from pathlib import Path
import math
import subprocess
import tempfile
import unittest


class WheelTests(unittest.TestCase):
    def test_controls(self):
        src = Path(__file__).with_name('ootfa_wheel.inc').read_text()
        sector = src[src.index('static s32 Wheel_Sector'):src.index('// Retain')]
        controls = src[src.index('static s32 Wheel_Input'):src.index('static Gfx* Wheel_Text')]
        points = ','.join('{%d,%d,%d}' % (round(70*math.sin(math.radians(a))),
                                          round(70*math.cos(math.radians(a))),
                                          ((a+22)//45)%8)
                          for a in range(0,360,5))
        code = r'''
#include <assert.h>
#include <stdbool.h>
typedef int s32;
typedef unsigned short u16;
typedef struct { u16 button; int stick_x, stick_y; } Pad;
typedef struct { Pad cur, press; } Input;
typedef struct { struct { Input input[1]; } state; } PlayState;
enum { BTN_L=32, BTN_R=16, BTN_B=16384, BTN_START=4096, BTN_CLEFT=2, BTN_CRIGHT=1, BTN_CDOWN=4 };
static int sWheelPick, sWheelHold, sWheelPage, sWheelButton, equipped, loads, allowed=1;
static int Wheel_Allowed(PlayState* p) { return allowed; }
static void Wheel_Equip(PlayState* p) { if (sWheelPick >= 0) ++equipped; }
static void Wheel_Load(PlayState* p) { ++loads; }
''' + next(line for line in src.splitlines() if line.startswith('#define WHEEL_OPEN')) + '\n' + sector + controls + '''
static int tick(int held, int pressed, int x, int y) {
    PlayState p = {0};
    Input* in = p.state.input;
    in->cur = (Pad){held,x,y};
    in->press.button = pressed;
    int consumed = Wheel_Input(&p);
    return consumed ? -1 : in->press.button;
}
static void open_dial(void) {
    for (int i=0;i<WHEEL_OPEN;i++) {
        assert(tick(BTN_L, i ? 0 : BTN_L,0,0) == (i+1 == WHEEL_OPEN ? -1 : 0));
    }
}
int main(void) {
    int points[][3] = {''' + points + '''};
    for (int i=0;i<72;i++) assert(Wheel_Sector(points[i][0],points[i][1]) == points[i][2]);
    assert(Wheel_Sector(0,23) == -1 && Wheel_Sector(24,0) == 2);
    assert(tick(BTN_L,BTN_L,0,0) == 0 && tick(0,0,0,0) == BTN_L);
    allowed = 0;
    assert(tick(BTN_L,BTN_L,0,0) == BTN_L && !sWheelHold);
    allowed = 1;
    open_dial();
    assert(sWheelButton == 2 && sWheelPage == 0 && loads == 1);
    tick(BTN_L|BTN_R,BTN_R,0,60);
    assert(sWheelPage == 1 && loads == 2);
    tick(BTN_L|BTN_CRIGHT,BTN_CRIGHT,0,60);
    assert(sWheelButton == 3);
    tick(0,0,0,60);
    assert(!sWheelHold && equipped == 1);
    open_dial();
    tick(0,0,0,0);
    open_dial();
    tick(BTN_L|BTN_B,BTN_B,70,0);
    open_dial();
    tick(BTN_START,BTN_START,70,0);
    assert(!sWheelHold && equipped == 1);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder)/'controls'
            subprocess.run(['cc','-xc','-std=c99','-fsanitize=undefined,bounds',
                            '-fno-sanitize-recover=all','-','-o',exe],input=code,text=True,check=True)
            subprocess.run([exe],check=True)
