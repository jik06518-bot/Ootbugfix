// Private build-time N64 texture encoder. Keep original unlettered spans
// verbatim. The old English title was flattened into the object on the cart.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIDE = 160, SS = 4, N = SIDE*SIDE };
typedef struct { uint8_t r,g,b,a; } Pixel;
static Pixel logo[N], fill[N];
static uint8_t type[SS*SIDE * SS*SIDE];

static void read_exact(void *out, size_t n) {
    if (fread(out,1,n,stdin) != n) exit(1);
}

static void shield(void) {
    int x,y;
    read_exact(logo,sizeof(logo));
    read_exact(fill,sizeof(fill));
    // The hilt, exposed blade, shield apex and outer left rim are native.
    // The donor is used only through the middle band covered by ZELDA.
    for (y=54;y<=114;y++) {
        int left = (y<62) ? 29 : (y<102) ? 26 : 28;
        // Cover the curved terminal of the old Z inside the upper rim.
        if (y>=60 && y<=78) left = (y<62) ? 22 : (y<73) ? 17 : 18;
        if (y>=79 && y<=81) left = 22;
        int right = (y<62) ? 72 : (y<109) ? 85 : 70;
        int row = y+4-(y-54+5)/10;
        for (x=left;x<=right;x++) {
            int col = (x*74+38)/77 + 1;
            logo[y*SIDE+x] = fill[row*SIDE+col];
        }
        // Keep the two shield rivets level where the inscription hid the left one.
        if (y>=77 && y<=89)
            for (x=18;x<=27;x++) logo[y*SIDE+x] = logo[y*SIDE+97-x];
        // Latin wordmark and registration symbol to the right of the rim.
        if (y>=57 && y<=108)
            memset(logo+y*SIDE+86,0,(SIDE-86)*sizeof(Pixel));
    }
}

// Coverage of a font glyph at 4x resolution. Pack the edge and the
// drop shadow into RGBA32 without extra in-game draws or a palette switch.
static int ink(int x,int y,int w,int h) {
    return x>=0 && x<w && y>=0 && y<h && type[y*w+x]>=128;
}

static int near(int x,int y,int w,int h,int radius) {
    for(int dy=-radius;dy<=radius;dy++)
        for(int dx=-radius;dx<=radius;dx++)
            if(dx*dx+dy*dy<=radius*radius && ink(x+dx,y+dy,w,h)) return 1;
    return 0;
}

enum Ink { WHITE, RUBY, IVORY };
static void word(int right, int top, int width, int height, enum Ink style) {
    const int w=width*SS,h=height*SS;
    read_exact(type,w*h);
    for(int y=-2;y<height+4;y++) for(int x=-2;x<width+4;x++){
        int dx=right-width+x,dy=top+y;
        if(dx<0 || dx>=SIDE || dy<0 || dy>=SIDE) continue;
        int r=0,g=0,b=0,a=0;
        for(int v=0;v<SS;v++) for(int u=0;u<SS;u++){
            int i=x*SS+u,j=y*SS+v;
            Pixel color;
            if(ink(i,j,w,h)) {
                if(style==IVORY) color=(Pixel){246,225,164,255};
                else if(style==WHITE) color=(Pixel){255,254,247,255};
                else if(!ink(i-3,j-4,w,h)) color=(Pixel){255,161,151,255};
                else if(!ink(i+4,j+5,w,h)) color=(Pixel){145,22,32,255};
                else color=(Pixel){251-32*j/h,55-35*j/h,62-25*j/h,255};
            } else if(near(i,j,w,h,4)) {
                color=style==RUBY ? (Pixel){71,13,22,255} : (Pixel){29,20,16,255};
            } else if(near(i-4,j-6,w,h,4)) color=(Pixel){22,12,17,243};
            else continue;
            r+=color.r*color.a; g+=color.g*color.a; b+=color.b*color.a; a+=color.a;
        }
        if(a) {
            Pixel* dst=&logo[dy*SIDE+dx];
            if(dst->a>25) { fprintf(stderr,"collision %d %d %d\n",dx,dy,dst->a); exit(2); }
            *dst=(Pixel){r/a,g/a,b/a,a/(SS*SS)};
        }
    }
}

int main(void) {
    shield();
    word(157,29,56,22,WHITE);
    word(157,62,66,46,RUBY);
    word(157,124,90,17,IVORY);
    if(getchar()!=EOF) return 3;
    return fwrite(logo,sizeof(logo),1,stdout)!=1;
}
