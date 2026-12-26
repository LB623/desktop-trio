// Run the firmware loop against the private serial pair used in ProbeChecks.
// Return the actual controller RAM, including boot, inversion and blanking.
#include <Arduino.h>
#include <Wire.h>
#include <iostream>

TwoWire Wire;
TestSerial Serial;
static uint32_t now=0;
static bool key=false;
void setup();
void loop();
void pinMode(int pin,int mode) { assert(pin==27 && mode==INPUT_PULLUP); }
int digitalRead(int pin) { assert(pin==27); return key ? LOW : 1; }
uint32_t millis() { return now; }
void delay(uint32_t ms) { now+=ms; }
uint32_t esp_random() { return 701; }

int main() {
    setup();
    int reported=0, button;
    while ((button=std::cin.get())!=EOF) {
        int n=std::cin.get();
        assert((button==0 || button==1) && n>=0);
        key=button;
        char data[255];
        std::cin.read(data,n);
        assert(std::cin);
        Serial.input.append(data,n);
        for (int ms=0; ms<10; ++ms) loop();
        assert(Serial.replies-reported<=1 && Serial.input.empty());
        if (Serial.replies>reported) {
            std::cout.put(char(Serial.last.size()));
            std::cout.write(Serial.last.data(),Serial.last.size());
        } else std::cout.put(0);
        reported=Serial.replies;
        std::cout.write(reinterpret_cast<const char *>(Wire.ram),pocket::BufferSize).flush();
        assert(std::cout);
    }
    return 0;
}
