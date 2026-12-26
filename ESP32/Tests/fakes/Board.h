#pragma once

// One executable per simulated board. No device or system clock is used.
#include <Arduino.h>
#include <Wire.h>
#include "Link.h"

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

inline void run(int passes) { for (int i=0; i<passes; ++i) loop(); }
inline void key(bool held,int passes) { down=held; run(passes); }
inline uint32_t session(uint32_t challenge) { return challenge==nonce ? 312 : 88; }

inline void status(uint32_t challenge,uint32_t seq,uint8_t screen,uint8_t taps) {
    char line[40];
    size_t n=heartbeat(line,challenge,seq ? session(challenge) : 0,seq,screen,taps);
    assert(Serial.last==std::string(line,n));
}

// One actor, or the empty pause snapshot sent by the Mac.
inline std::string packet(uint32_t challenge,uint32_t seq,bool hidden=false,uint8_t version=Protocol,
                          Move move=Move::Rest,uint8_t frame=0) {
    uint8_t bytes[40]={version,Artwork};
    auto word=[&](int i,uint32_t v) {
        for (int j=0; j<4; ++j) bytes[i+j]=uint8_t(v>>(8*j));
    };
    word(2,challenge); word(6,session(challenge)); word(10,seq); word(14,seq*4);
    if (hidden) bytes[18]=Hidden;
    else {
        bytes[29]=1; bytes[30]=9; bytes[31]=uint8_t(Role::Dali);
        bytes[33]=uint8_t(move); bytes[34]=frame;
        bytes[36]=move==Move::Rest ? 1:228; bytes[38]=64; bytes[39]=30;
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
