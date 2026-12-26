#pragma once

#include "../VirtualBus.h"

struct TwoWire : pocket::VirtualBus {
    void begin(int sda,int scl,int hz) { assert(sda==21 && scl==22 && hz==400000); }
    void setTimeOut(int ms) { assert(ms==20); }
};
extern TwoWire Wire;
