// Run the actual Arduino entry points. Observe only serial replies and LCD RAM.
#include <Arduino.h>
#include <Wire.h>
#include "Link.h"
#include <iostream>

using namespace pocket;
void setup();
void loop();
TwoWire Wire;
TestSerial Serial;
static constexpr uint32_t nonce=0x1234abcd;
static uint32_t now=0;
static bool down=false;

void pinMode(int pin,int mode) { assert(pin==27 && mode==INPUT_PULLUP); }
int digitalRead(int pin) { assert(pin==27); return down ? LOW : 1; }
uint32_t millis() { return now; }
void delay(uint32_t ms) { now+=ms; }
uint32_t esp_random() { return nonce; } // Force the repeated-challenge fallback.

static void run(int passes) { for (int i=0; i<passes; ++i) loop(); }
static void key(bool held,int passes) { down=held; run(passes); }
static uint32_t session(uint32_t challenge) { return challenge==nonce ? 312 : 88; }

static void status(uint32_t challenge,uint32_t seq,uint8_t screen,uint8_t taps) {
    char line[40];
    size_t n=heartbeat(line,challenge,seq ? session(challenge) : 0,seq,screen,taps);
    assert(Serial.last==std::string(line,n));
}

// One still actor, or the empty pause snapshot sent by the Mac.
static std::string packet(uint32_t challenge,uint32_t seq,bool hidden=false,uint8_t version=Protocol) {
    uint8_t bytes[40]={version,Artwork};
    auto word=[&](int i,uint32_t v) {
        for (int j=0; j<4; ++j) bytes[i+j]=uint8_t(v>>(8*j));
    };
    word(2,challenge); word(6,session(challenge)); word(10,seq); word(14,seq*4);
    if (hidden) bytes[18]=Hidden;
    else {
        bytes[29]=1; bytes[30]=9; bytes[31]=uint8_t(Role::Dali);
        bytes[36]=1; bytes[38]=64; bytes[39]=30; // One tick at (64,30).
    }
    const char digits[]="0123456789ABCDEF";
    std::string line="@S";
    auto hex=[&](uint8_t b) { line+=digits[b>>4]; line+=digits[b&15]; };
    uint16_t crc=crcStep(0xffff,'S');
    for (int i=0; i<(hidden ? 30 : 40); ++i) {
        crc=crcStep(crc,bytes[i]);
        hex(bytes[i]);
    }
    hex(crc>>8); hex(crc);
    return line+"\n";
}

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

int main() {
    Wire.fail=true;
    setup();
    status(nonce,0,0,0);
    Wire.fail=false;
    run(1500);
    assert(!Wire.uploads);
    run(41);
    status(nonce,0,1,0);
    card(false);
    uint8_t usb[BufferSize];
    memcpy(usb,Wire.ram,BufferSize);
    key(true,80);
    for (int i=0; i<BufferSize; ++i) assert((usb[i]^Wire.ram[i])==255);
    key(false,80);
    assert(memcmp(usb,Wire.ram,BufferSize)==0);

    Serial.input=packet(nonce,1,false,Protocol+1);
    run(41);
    card(true);
    // Interrupted line and a fresh packet straddling the 512-byte loop budget.
    Serial.input=std::string(500,'?')+"@S01"+packet(nonce,1);
    loop();
    assert(Serial.available()>0);
    status(nonce,0,1,0);
    run(41);
    status(nonce,1,1,0);
    actor();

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
    run(41);
    blank();
    key(true,520);
    status(nonce,2,1,1);
    Serial.input=packet(nonce,3);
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
    run(40);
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
    std::cout<<"PASS setup/loop, missing LCD, USB/invert, UPD, fragmented handshake, "
               "debounce, long press, hidden, LCD retry, TX recovery, 1400ms timeout, reconnect and timer wrap\n";
}
