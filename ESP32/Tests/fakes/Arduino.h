#pragma once

#include <cassert>
#include <cstdint>
#include <string>

constexpr int LOW=0, INPUT_PULLUP=5;
void pinMode(int pin,int mode);
int digitalRead(int pin);
uint32_t millis();
void delay(uint32_t ms);
uint32_t esp_random();
#ifdef POCKET_RGB_PINS
uint32_t ledcSetup(uint8_t channel,uint32_t hz,uint8_t bits);
void ledcAttachPin(uint8_t pin,uint8_t channel);
void ledcWrite(uint8_t channel,uint32_t value);
int analogRead(uint8_t pin);
#endif

struct TestSerial {
    std::string input, last;
#if defined(POCKET_RGB_PINS) || defined(POCKET_PORTRAIT_TEST)
    std::string reports;
#endif
    int space=128, replies=0;
    void setRxBufferSize(int n) { assert(n>=1024); }
    void begin(int baud) { assert(baud==115200); }
    int available() const { return int(input.size()); }
    int read() {
        assert(available());
        char c=input.front();
        input.erase(0,1);
        return c;
    }
    int availableForWrite() const { return space; }
    size_t write(const uint8_t *bytes,size_t n) {
        assert(n==39 && int(n)<=space);
        last.assign(reinterpret_cast<const char *>(bytes),n);
#if defined(POCKET_RGB_PINS) || defined(POCKET_PORTRAIT_TEST)
        reports+=last;
#endif
        ++replies;
        return n;
    }
};
extern TestSerial Serial;
