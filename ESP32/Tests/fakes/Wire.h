#pragma once

#include "../VirtualBus.h"

struct TwoWire : pocket::VirtualBus {
    int failures=0, attempts=0, transfers=0;
    bool ready=false, configured=false;
    bool begin(int sda,int scl,int hz) {
        assert(!ready && sda==21 && scl==22 && hz==400000);
        ready=++attempts>failures;
        return ready;
    }
    void setTimeOut(int ms) { assert(ready && ms==20); configured=true; }
    void beginTransmission(int address) {
        assert(ready && configured);
        ++transfers;
        VirtualBus::beginTransmission(address);
    }
};
extern TwoWire Wire;
