// Run the actual Arduino entry points. Observe only serial replies and LCD RAM.
#include "fakes/Board.h"
#include "Standalone.h"
#include <iostream>

static void card(bool update) {
    auto column=[](int x) {
        int bits=0;
        for (int i=0; i<7; ++i) {
            int y=9+2*i;
            if (Wire.ram[y/8*Width+47+2*x]&(1<<(y%8))) bits|=1<<i;
        }
        return bits;
    };
    assert(Wire.ram[0]==0x3f && Wire.ram[BufferSize-1]==0xfc);
    // Sample one distinctive stroke in each 5x7 letter of USB or UPD.
    assert(column(0)==63 && column(8)==(update ? 9 : 73) && column(16)==(update ? 28 : 54));
}

static void actor() {
    Snapshot s{};
    s.count=1;
    s.actors[0]={9,Role::Dali,0,Move::Rest,0,1,64,30};
    uint8_t expected[BufferSize], empty[BufferSize]={};
    render(s,expected);
    assert(memcmp(expected,empty,BufferSize)!=0);
    assert(memcmp(Wire.ram,expected,BufferSize)==0);
}

static void blank() { for (uint8_t b:Wire.ram) assert(b==0); }

static void localFrame(uint32_t elapsed) {
    uint8_t expected[BufferSize];
    render(standalone(elapsed),expected);
    assert(!memcmp(expected,Wire.ram,BufferSize));
}

static void startup() {
    // Two failed controller starts across rollover. There must be no LCD
    // transaction before Wire has buffers, even while heartbeats continue.
    now=UINT32_MAX-700;
    Wire.failures=2;
    Wire.fail=true;
    setup();
    for (int t=0; t<3000; ++t) {
        loop();
        assert(Wire.attempts==1+t/1500 && !Wire.transfers && !Wire.uploads);
        assert(Serial.replies==1+t/500);
        status(nonce,0,2,0);
    }
    loop();
    assert(Wire.attempts==3 && Wire.transfers==1);
    status(nonce,0,0,0);
    Wire.fail=false;
    key(true,1499);
    assert(!Wire.uploads);
    key(true,1700); // Holding during a missing panel must not start the show.
    assert(Wire.attempts==3 && Wire.uploads>=8);
    status(nonce,0,1,0);
    card(false);
    key(false,80);
    uint8_t usb[BufferSize];
    memcpy(usb,Wire.ram,BufferSize);
    auto idle=[&] { assert(memcmp(usb,Wire.ram,BufferSize)==0); };
    auto inverted=[&] {
        for (int i=0; i<BufferSize; ++i) assert((usb[i]^Wire.ram[i])==255);
    };
    key(true,14); key(false,12); key(true,29); key(false,100);
    idle();
    key(true,120);
    card(false);
    assert(Wire.ram[3*Width+39]==0x3c);
    key(false,29);
    card(false);
    key(false,50);
    inverted();
    run(220);
    inverted();
    run(80);
    idle();

    // Both the timer boundary and the exact release millisecond matter.
    for (int duration:{1199,1200,1201}) {
        now=UINT32_MAX-700;
        key(true,duration);
        if (duration<=1200) card(false);
        else localFrame(0);
        key(false,1);
        if (duration==1199) {
            run(80);
            inverted();
            run(310);
        } else {
            localFrame(0);
            run(1200+ShowMillis-duration-1);
            localFrame(ShowMillis-40);
            loop();
        }
        idle();
    }
    key(true,1199);
    key(false,3); key(true,7); key(false,80); // Brief bounce across 1200.
    inverted();
    run(310);
    idle();

    // Interrupt a local performance by losing the LCD. A held key cannot
    // restart it when a new panel comes up with random contents.
    key(true,1250);
    Wire.fail=true;
    int uploads=Wire.uploads;
    run(200);
    assert(Wire.uploads==uploads);
    memset(Wire.ram,0xaa,BufferSize);
    Wire.fail=false;
    run(1700);
    assert(Wire.uploads>=uploads+8);
    idle();
    key(false,80);
    idle();

    // Exactly one complete play crosses the timer boundary. Verify the
    // controller RAM on every 40 ms boundary, including the last frame.
    now=UINT32_MAX-1500;
    key(true,1200);
    card(false);
    int replies=Serial.replies;
    for (uint32_t elapsed=0; elapsed<ShowMillis; elapsed+=40) {
        run(40);
        localFrame(elapsed);
    }
    assert(Serial.replies-replies>=16);
    loop();
    idle();
    key(true,1600);
    idle();
    key(false,80);
    idle();

    // UPD wins even during a show. A new button press cannot hide it.
    key(true,1400);
    Serial.input=packet(nonce,1,false,Protocol+1);
    loop();
    card(true);
    key(false,80); key(true,1450); key(false,80);
    card(true);
}

int main() {
    startup();
    // Interrupted line and a fresh packet straddling the 512-byte loop budget.
    key(true,18); // A local press still debouncing when the handshake arrives.
    Serial.input=std::string(500,'?')+"@S01"+packet(nonce,1);
    loop();
    assert(Serial.available()>0);
    status(nonce,0,1,0);
    run(41);
    status(nonce,1,1,0);
    actor();
    key(false,40);

    int replies=Serial.replies;
    key(true,14); key(false,9); key(true,30);
    assert(Serial.replies==replies);
    loop();
    assert(Serial.replies==replies+1);
    status(nonce,1,1,1);
    run(600);
    status(nonce,1,1,1);
    key(false,40);

    Serial.input=packet(nonce,2,true);
    loop();
    blank();
    key(true,520);
    status(nonce,2,1,1);
    Serial.input=packet(nonce,3);
    loop();
    actor();
    run(520); // Still held on resume. No deferred tap.
    actor();
    status(nonce,3,1,1);
    key(false,40);

    // Loss during an update. A new panel has no copy of the previous image.
    Wire.fail=true;
    Serial.input=packet(nonce,4,true);
    run(41);
    status(nonce,4,2,1);
    memset(Wire.ram,0xaa,BufferSize);
    Wire.fail=false;
    Serial.input=packet(nonce,5);
    run(850);
    Serial.input=packet(nonce,6);
    run(850);
    status(nonce,6,1,1);
    actor();

    // A busy TX buffer must never truncate a heartbeat or drop a counted tap.
    Serial.input=packet(nonce,7);
    replies=Serial.replies;
    Serial.space=38;
    key(true,80); key(false,520);
    assert(Serial.replies==replies);
    Serial.space=128;
    loop();
    status(nonce,7,1,2);

    Serial.input=packet(nonce,8);
    uint32_t arrival=millis();
    run(1200);
    Serial.input=packet(nonce,9);
    Serial.input[2]='F'; // Corrupt packet cannot prolong the previous session.
    run(200);
    assert(millis()-arrival==1400);
    status(nonce,8,1,2);
    actor();
    Serial.input=packet(nonce,9); // Old sender at the exact timeout.
    loop();
    status(~nonce,0,1,2);
    blank();
    key(true,1650); key(false,100); // No test card after a real link.
    blank();

    // Reconnect after a long idle period. The next heartbeat crosses millis() rollover.
    now=UINT32_MAX-300;
    Serial.input=packet(~nonce,1);
    run(41);
    status(~nonce,1,1,2);
    actor();
    Serial.input=packet(~nonce,2);
    run(600);
    assert(millis()<600);
    status(~nonce,2,1,2);
    actor();
    std::cout<<"PASS setup/loop, controller retry, missing LCD, USB, short press, single play, UPD, fragmented handshake, "
               "debounce, long press, hidden, LCD retry, TX recovery, 1400ms timeout, reconnect and timer wrap\n";
}
