// 25 Hz recording of real setup()/loop() output on the simulated ST7567A.
// stdout is raw 512-byte display pages. stderr is the synchronized cue sheet.
#include "fakes/Board.h"
#include <cstdio>

static const char *phase(int f) {
    if (f>=445) return "timeout";
    if (f>=410) return "resumed";
    if (f>=392) return "hidden";
    if (f>=370) return "mac";
    if ((f>=77 && f<287) || f>=347) return "play";
    if (f>=25 && f<33) return "invert";
    if ((f>=21 && f<25) || (f>=48 && f<77) || (f>=318 && f<347)) return "hold";
    return "usb";
}

int main() {
    setup();
    const uint32_t origin=millis();
    uint8_t usb[BufferSize]={};
    int sequence=0;
    std::fprintf(stderr,"frame,ms,key,phase,replies,uploads\n");
    for (int f=0; f<525; ++f) {
        // Hold through the entire first performance. Tap again during
        // the second and keep it down across the incoming live handshake.
        down=(f>=20 && f<24) || (f>=47 && f<302) || (f>=317 && f<351) ||
             (f>=355 && f<374) || (f>=450 && f<514);
        if (f>=370 && f<392)
            Serial.input=packet(nonce,++sequence,false,Protocol,Move::Forge,71+(f-370)*60/25);
        if (f==392 || f==410) Serial.input=packet(nonce,++sequence,f==392);
        loop();
        if (f==370) status(nonce,1,1,0);
        if (f==445) status(~nonce,0,1,0);
        if (f==392 || f==445) for (uint8_t value:Wire.ram) assert(!value);
        run(39);
        assert(millis()-origin==uint32_t((f+1)*40) && Serial.input.empty());
        if (!f) memcpy(usb,Wire.ram,BufferSize);
        const char *cue=phase(f);
        if (!strcmp(cue,"usb")) assert(!memcmp(usb,Wire.ram,BufferSize));
        if (!strcmp(cue,"invert"))
            for (int i=0; i<BufferSize; ++i) assert((usb[i]^Wire.ram[i])==255);
        if (!strcmp(cue,"hold")) assert(Wire.ram[0]==0x3f && Wire.ram[3*Width+39]==0x3c);
        if (!strcmp(cue,"play"))
            for (int i=0; i<4; ++i) {
                bool ink=false;
                for (int x=9+32*i; x<19+32*i; ++x) ink|=Wire.ram[Width+x]!=0;
                assert(ink);
            }
        if (f>=370) {
            const bool blank=(f>=392 && f<410) || f>=445;
            bool visible=false;
            for (int i=0; i<BufferSize; ++i) {
                if (!Wire.ram[i]) continue;
                // Dali alone, including the strike sparks at x=86.
                assert(!blank && i%Width>=50 && i%Width<=86);
                visible=true;
            }
            assert(visible!=blank);
        }
        std::fprintf(stderr,"%d,%d,%d,%s,%d,%d\n",f,f*40,int(down),cue,Serial.replies,Wire.uploads);
        const size_t n=std::fwrite(Wire.ram,1,BufferSize,stdout);
        assert(n==BufferSize);
    }
    return std::fflush(stdout)!=0;
}
