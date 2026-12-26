#pragma once

#include "Pocket.h"
#include <cassert>
#include <cstring>

namespace pocket {
struct VirtualBus {
    uint8_t bytes[65], ram[BufferSize] = {};
    int cursor=0, uploads=0, count=0;
    bool fail=false;
    void beginTransmission(int address) { assert(address==0x3f); count=0; }
    size_t write(uint8_t b) { assert(count<65); bytes[count++]=b; return 1; }
    size_t write(const uint8_t *buf,size_t n) {
        for (size_t i=0; i<n; ++i) write(buf[i]);
        return n;
    }
    int endTransmission() {
        if (fail) return 2;
        if (!count) return 0;
        if (bytes[0]==0) {
            if (count==4) {
                assert(bytes[1]>=0xb0 && bytes[1]<=0xb3);
                assert((bytes[2]&0xf0)==0x10 && bytes[3]<16);
                cursor=(bytes[1]-0xb0)*Width+(bytes[2]-16)*16+bytes[3];
            } else assert(count==2);
        } else {
            assert(bytes[0]==0x40 && cursor+count-1<=BufferSize);
            memcpy(ram+cursor,bytes+1,count-1);
            ++uploads;
        }
        return 0;
    }
};
}  // namespace pocket
