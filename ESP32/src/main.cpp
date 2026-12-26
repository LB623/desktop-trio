#include <Arduino.h>
#include <Wire.h>
#include "Display.h"
#include "Link.h"

using namespace pocket;
namespace {
Display<TwoWire> lcd(Wire);
Receiver linkState;
uint8_t pixels[BufferSize];
uint8_t screen = 0, presses = 0;
uint32_t lastProbe = 0, lastBeat = 0, lastPaint = 0, edgeAt = 0;
bool rawButton = false, pressed = false, pairedOnce = false;

void sendStatus(uint32_t now) {
    char line[40];
    size_t n = heartbeat(line,linkState.challenge(),linkState.session(),
                         linkState.sequence(),screen,presses);
    if (Serial.availableForWrite() < int(n)) return;
    Serial.write(reinterpret_cast<const uint8_t *>(line),n);
    lastBeat = now;
}

void identify(uint32_t now) {
    uint32_t challenge = esp_random();
    if (!challenge || challenge == linkState.challenge()) challenge = ~linkState.challenge();
    linkState.start(challenge);
    sendStatus(now);
}

void checkScreen(uint32_t now) {
    lastProbe = now;
    const uint8_t result = lcd.probe();
    if (result) screen = (result==2 ? 0 : 2);
    else if (screen!=1) screen = lcd.begin([](uint32_t ms){ delay(ms); }) ? 1 : 2;
}

// Corner marks and USB before the first link make orientation and missing
// columns visible without a laptop. A held test button inverts this card.
void testCard(bool update) {
    const uint8_t usb[] = {63,64,64,64,63,0,38,73,73,73,50,0,127,73,73,73,54};
    const uint8_t upd[] = {63,64,64,64,63,0,127,9,9,9,6,0,127,65,65,34,28};
    const uint8_t *text = update ? upd : usb;
    memset(pixels,0,sizeof pixels);
    for (int x=0; x<17; ++x) {
        for (int y=0; y<7; ++y) {
            if (!(text[x] & (1<<y))) continue;
            for (int k=0; k<4; ++k) {
                int row = 9 + y*2 + k/2;
                pixels[(row/8)*Width + 47 + x*2 + k%2] |= 1<<(row%8);
            }
        }
    }
    for (int x=0; x<Width; ++x) {
        pixels[x] |= x==0 || x==Width-1 ? 0x3f : (x<9 || x>=Width-9);
        pixels[3*Width+x] |= x==0 || x==Width-1 ? 0xfc : (x<9 || x>=Width-9 ? 0x80 : 0);
    }
    if (pressed && !update) for (uint8_t &p:pixels) p = ~p;
}
}  // namespace

void setup() {
    pinMode(Button,INPUT_PULLUP);
    Serial.setRxBufferSize(1024);
    Serial.begin(115200);
    Wire.begin(Sda,Scl,400000);
    Wire.setTimeOut(20);
    delay(20);
    checkScreen(millis());
    identify(millis());
}

void loop() {
    uint32_t now = millis();
    if (linkState.expired(now)) identify(now);
    const bool wasConnected = linkState.session()!=0;
    // Bound each pass so a busy serial port cannot starve the display.
    for (int i=0; i<512 && Serial.available(); ++i)
        if (linkState.receive(char(Serial.read()),now)) pairedOnce = true;
    bool report = !wasConnected && linkState.session();
    const bool down = digitalRead(Button)==LOW;
    if (down!=rawButton) { rawButton=down; edgeAt=now; }
    if (pressed!=down && now-edgeAt>=30) {
        pressed=down;
        if (pressed && linkState.session() && !(linkState.sample(now).flags & Hidden)) {
            ++presses;
            report=true;
        }
    }
    if (now-lastProbe>=1500) {
        uint8_t before = screen;
        checkScreen(now);
        report |= before!=screen;
    }
    if (screen==1 && now-lastPaint>=40) {
        lastPaint=now;
        if (linkState.updateNeeded() || !pairedOnce) testCard(linkState.updateNeeded());
        else render(linkState.sample(now),pixels);
        if (!lcd.show(pixels)) { screen=2; report=true; }
    }
    if (report || now-lastBeat>=500) sendStatus(now);
    delay(1);
}
