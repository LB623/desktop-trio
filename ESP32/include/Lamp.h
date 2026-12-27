#pragma once

#include "Link.h"

namespace pocket {
// No extra pins on the shipping KEYES profile. A board-specific build
// supplies the three channels and polarity, plus optional ADC thresholds.
class Lamp {
    uint8_t available=0;
    bool shaded=false;
#ifdef POCKET_RGB_PINS
    RGB output={};
#ifdef POCKET_LIGHT_PIN
    bool pending=false;
    uint32_t sampleAt=0, changedAt=0;
#endif
#endif
public:
    uint8_t capabilities() const { return available; }
    bool covered() const { return shaded; }

    void begin() {
#if defined(POCKET_RGB_PINS)
        const int pins[]={POCKET_RGB_PINS};
        static_assert(sizeof pins/sizeof pins[0]==3,"Set R, G and B pins");
        for (int i=0;i<3;++i) if (!ledcSetup(i,2000,8)) return;
        for (int i=0;i<3;++i) {
            ledcWrite(i,POCKET_RGB_INVERT ? 255 : 0);
            ledcAttachPin(pins[i],i);
        }
        available=1;
#ifdef POCKET_LIGHT_PIN
        static_assert(POCKET_LIGHT_DARK!=POCKET_LIGHT_BRIGHT,"Separate the two thresholds");
        available|=2;
#endif
#endif
    }

    bool update(RGB rgb, uint32_t now) {
        if (!available) return false;
#if defined(POCKET_RGB_PINS)
        if (rgb.r!=output.r || rgb.g!=output.g || rgb.b!=output.b) {
            const uint8_t values[]={rgb.r,rgb.g,rgb.b};
            for (int i=0;i<3;++i) ledcWrite(i,POCKET_RGB_INVERT ? 255-values[i] : values[i]);
            output=rgb;
        }
#endif
#if defined(POCKET_RGB_PINS) && defined(POCKET_LIGHT_PIN)
        if (!rgb.on()) {
            const bool changed=shaded;
            shaded=pending=false;
            return changed;
        }
        if (now-sampleAt<20) return false;
        sampleAt=now;
        const int raw=analogRead(POCKET_LIGHT_PIN);
        const int dark=POCKET_LIGHT_DARK, bright=POCKET_LIGHT_BRIGHT;
        // Either divider polarity is possible. Between thresholds retain
        // the last candidate, then require 80 ms of stability.
        const bool next=(dark<bright ? raw<=dark : raw>=dark) ? true :
                        (dark<bright ? raw>=bright : raw<=bright) ? false : pending;
        if (next!=pending) { pending=next; changedAt=now; }
        if (shaded!=pending && now-changedAt>=80) {
            shaded=pending;
            return true;
        }
#else
        (void)rgb;
        (void)now;
#endif
        return false;
    }
};
}  // namespace pocket
