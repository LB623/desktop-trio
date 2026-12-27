// Host-only 10 ms slices. The test pins 100-103 do not exist on an ESP32.
// stdin: ambient byte, flags (button, LCD fault), serial length byte, data.
// stdout: RGB bytes, LCD pages, report length byte, H/A bytes.
#include "fakes/Board.h"
#include <iostream>

static uint8_t raw, rgb[3];
#ifdef POCKET_RGB_PINS
static uint8_t configured=0, attached=0;

uint32_t ledcSetup(uint8_t channel,uint32_t hz,uint8_t bits) {
    assert(channel==configured++ && hz==2000 && bits==8);
    return hz;
}
void ledcAttachPin(uint8_t pin,uint8_t channel) {
    assert(channel==attached++ && pin==100+channel);
}
void ledcWrite(uint8_t channel,uint32_t value) {
    assert(channel<3 && value<256);
    rgb[channel]=POCKET_RGB_INVERT ? 255-value : value;
}
int analogRead(uint8_t pin) {
    assert(pin==103);
    return raw;
}
#endif

int main() {
    setup();
#ifdef POCKET_RGB_PINS
    assert(configured==3 && attached==3);
#endif
    int sample;
    while ((sample=std::cin.get())!=EOF) {
        raw=sample;
        int flags=std::cin.get(), n=std::cin.get();
        assert(flags>=0 && flags<=3 && n>=0);
        down=flags&1;
        Wire.fail=flags&2;
        char bytes[255];
        std::cin.read(bytes,n);
        assert(std::cin);
        Serial.input.append(bytes,n);
        run(10);
        assert(Serial.input.empty() && Serial.reports.size()<256);
        std::cout.write(reinterpret_cast<const char *>(rgb),3);
        std::cout.write(reinterpret_cast<const char *>(Wire.ram),BufferSize);
        std::cout.put(char(Serial.reports.size()));
        std::cout<<Serial.reports<<std::flush;
        assert(std::cout);
        Serial.reports.clear();
    }
}
