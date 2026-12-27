#include <Arduino.h>
#include <Wire.h>
#include "Display.h"
#include "Lamp.h"
#include "Link.h"
#include "Standalone.h"

using namespace pocket;
namespace {
Display<TwoWire> lcd(Wire);
Receiver linkState;
Lamp lamp;
RGB displayedLight={};
uint8_t pixels[BufferSize];
uint8_t screen = 0, presses = 0;
uint32_t lastProbe = 0, lastBeat = 0, lastPaint = 0, edgeAt = 0;
bool rawButton = false, pressed = false, pairedOnce = false;
bool busReady = false;
enum class Startup { Idle, Holding, Inverted, Playing };
Startup startup = Startup::Idle;
uint32_t modeAt = 0;
constexpr uint32_t HoldMillis = 1200;

void sendStatus(uint32_t now) {
    char line[40];
    size_t n = heartbeat(line,linkState.challenge(),linkState.session(),
                         linkState.sequence(),screen,presses);
    if (Serial.availableForWrite() < int(n)) return;
    Serial.write(reinterpret_cast<const uint8_t *>(line),n);
    lastBeat = now;
    const uint8_t features=lamp.capabilities() | (linkState.hasPortraitSeat() ? 4:0);
    if (features && linkState.session() && screen==1 &&
        !(linkState.sample(now).flags & Hidden) && Serial.availableForWrite()>=39) {
        static uint8_t counter=0;
        n=accessory(line,linkState.challenge(),linkState.session(),linkState.sequence(),
                    features,lamp.covered(),++counter);
        if (Serial.write(reinterpret_cast<const uint8_t *>(line),n)==n) {
            linkState.offerLamp(features&1);
            linkState.offerPortrait(features&4);
        }
    }
}

void identify(uint32_t now) {
    uint32_t challenge = esp_random();
    if (!challenge || challenge == linkState.challenge()) challenge = ~linkState.challenge();
    linkState.start(challenge);
    sendStatus(now);
}

void checkScreen(uint32_t now) {
    lastProbe = now;
    if (!busReady) {
        busReady = Wire.begin(Sda,Scl,400000);
        if (!busReady) { screen=2; return; }
        Wire.setTimeOut(20);
    }
    const uint8_t result = lcd.probe();
    if (result) screen = (result==2 ? 0 : 2);
    else if (screen!=1) screen = lcd.begin([](uint32_t ms){ delay(ms); }) ? 1 : 2;
}

// A press belongs to the mode where it started. In particular, holding a
// key across a handshake or the end of the local show cannot queue a tap.
bool button(uint32_t now) {
    static bool local = false;
    static uint32_t session = 0;
    const bool available = !pairedOnce && !linkState.updateNeeded() && screen==1;
    if (!available) startup=Startup::Idle;
    const bool down = digitalRead(Button)==LOW;
    // Include the exact release edge in the hold duration. A brief rebound
    // after a shorter press must never extend it through the threshold.
    const bool held = rawButton && now-edgeAt>=30;
    if (down!=rawButton) {
        rawButton=down;
        edgeAt=now;
        if (down) {
            local=available && startup!=Startup::Playing;
            session=(linkState.sample(now).flags & Hidden) ? 0 : linkState.session();
        }
    }
    if (pressed!=down && now-edgeAt>=30) {
        pressed=down;
        if (pressed && session && session==linkState.session() && !(linkState.sample(now).flags & Hidden)) {
            ++presses;
            return true;
        }
        if (pressed && local && available) {
            startup=Startup::Holding;
            modeAt=edgeAt;
        } else if (!pressed && startup==Startup::Holding) {
            startup=Startup::Inverted;
            modeAt=now;
        }
    }
    const uint32_t elapsed=now-modeAt;
    if (startup==Startup::Holding && held && elapsed>=HoldMillis) {
        startup=Startup::Playing;
        modeAt=now;
    } else if ((startup==Startup::Inverted && elapsed>=300) ||
               (startup==Startup::Playing && elapsed>=ShowMillis)) {
        startup=Startup::Idle;
    }
    return false;
}

// Corner marks and USB make orientation and missing columns visible.
void testCard(bool update,uint32_t elapsed) {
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
    if (startup==Startup::Holding) {
        const int fill=elapsed>=HoldMillis ? 48 : int(elapsed*48/HoldMillis);
        for (int x=0; x<50; ++x)
            pixels[3*Width+39+x] |= (x==0 || x==49 || x<=fill) ? 0x3c : 0x24;
    } else if (startup==Startup::Inverted) {
        for (uint8_t &p:pixels) p = ~p;
    }
}
}  // namespace

void setup() {
    pinMode(Button,INPUT_PULLUP);
    lamp.begin();
    Serial.setRxBufferSize(1024);
    Serial.begin(115200);
    delay(20);
    checkScreen(millis());
    identify(millis());
}

void loop() {
    uint32_t now = millis();
    bool repaint=linkState.expired(now);
    if (repaint) identify(now);
    const bool wasConnected = linkState.session()!=0;
    const bool portraitSeat = linkState.hasPortraitSeat();
    const bool update = linkState.updateNeeded();
    bool accepted=false, visibleAgain=false;
    // Bound each pass so a busy serial port cannot starve the display.
    for (int i=0; i<512 && Serial.available(); ++i)
        if (linkState.receive(char(Serial.read()),now)) accepted=true;
    if (accepted) {
        static bool hidden=false;
        bool next=(linkState.sample(now).flags & Hidden)!=0;
        visibleAgain=hidden && !next;
        // Never leave the previous user's portrait on the LCD after a
        // replacement or a removal between regular 40 ms refreshes.
        repaint |= !wasConnected || hidden!=next || portraitSeat || linkState.hasPortraitSeat();
        hidden=next;
        pairedOnce=true;
    }
    repaint |= update!=linkState.updateNeeded();
    bool report = (!wasConnected && linkState.session()) || (visibleAgain && lamp.capabilities()) ||
                  portraitSeat!=linkState.hasPortraitSeat();
    if (now-lastProbe>=1500) {
        uint8_t before = screen;
        checkScreen(now);
        report |= before!=screen;
    }
    const bool playing=startup==Startup::Playing;
    report |= button(now);
    repaint |= playing!=(startup==Startup::Playing);
    const RGB target=linkState.light(now);
    repaint |= lamp.capabilities() && target.on()!=displayedLight.on();
    if (screen==1 && (repaint || now-lastPaint>=40)) {
        lastPaint=now;
        if (startup==Startup::Playing) render(standalone(now-modeAt),pixels);
        else if (linkState.updateNeeded() || !pairedOnce) testCard(linkState.updateNeeded(),now-modeAt);
        else render(linkState.sample(now),pixels);
        if (!lcd.show(pixels)) { screen=2; report=true; }
        else displayedLight=target;
    }
    // Change the lamp with the LCD that owns this pose, never a frame early.
    if (screen!=1) {
        displayedLight={};
        linkState.offerLamp(false);
        linkState.offerPortrait(false);
    }
    report |= lamp.update(displayedLight,now);
    if (report || now-lastBeat>=500) sendStatus(now);
    delay(1);
}
