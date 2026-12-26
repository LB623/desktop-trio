#pragma once

#include "Pocket.h"
#include <string.h>

namespace pocket {
// KEYES LCD_128X32_DOT (ST7567A). These are the module's electrical
// settings, including its 1/33 duty cycle. This is not an SSD1306 display.
constexpr uint8_t Address = 0x3f;
constexpr int Sda = 21, Scl = 22, Button = 27;

template<class Bus> class Display {
    Bus &bus;
    uint8_t previous[BufferSize] = {};
    bool ready = false;

    bool send(uint8_t control, const uint8_t *data, size_t n) {
        bus.beginTransmission(Address);
        bool sent = bus.write(control)==1 && bus.write(data,n)==n;
        return bus.endTransmission()==0 && sent;
    }
    bool command(uint8_t cmd) { return send(0,&cmd,1); }
    bool clearPages() {
        ready = false;
        memset(previous,0,sizeof previous);
        return show(previous);
    }
public:
    explicit Display(Bus &b):bus(b) {}

    uint8_t probe() {
        bus.beginTransmission(Address);
        return bus.endTransmission();
    }

    bool begin(void (*waitMs)(uint32_t)) {
        ready = false;
        // Match KEYES project 17 on every initialization, including a
        // reconnect. Clear DDRAM before display-on and again after it.
        waitMs(10);
        if (!command(0xe2)) return false;
        waitMs(10);
        const uint8_t power[] = {0xa3,0xa0,0xc8,0x22,0x81,0x30,0x2c,0x2e,0x2f};
        for (uint8_t cmd:power) if (!command(cmd)) return false;
        if (!clearPages()) return false;
        const uint8_t scan[] = {0xff,0x72,0xfe,0xd6,0x90,0x9d,0xaf,0x40};
        for (uint8_t cmd:scan) if (!command(cmd)) return false;
        return clearPages();
    }

    bool show(const uint8_t *pixels) {
        for (int row=0; row<Height/8; ++row) {
            const int base = row*Width;
            int left=0, right=Width;
            if (ready) {
                while (left<right && pixels[base+left]==previous[base+left]) ++left;
                while (left<right && pixels[base+right-1]==previous[base+right-1]) --right;
            }
            while (left<right) {
                // Keep data plus control byte inside the Wire transmit buffer.
                const int n = right-left > 64 ? 64 : right-left;
                const uint8_t commands[] = {
                    uint8_t(0xb0+row), uint8_t(0x10+(left>>4)), uint8_t(left&15)
                };
                if (!send(0,commands,sizeof commands) || !send(0x40,pixels+base+left,n)) {
                    ready = false;
                    return false;
                }
                left += n;
            }
        }
        if (pixels != previous) memcpy(previous,pixels,sizeof previous);
        ready = true;
        return true;
    }
};
}  // namespace pocket
