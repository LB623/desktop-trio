// Real setup(), loop(), receiver, renderer and display driver. Only the
// Arduino peripherals are simulated. Elapsed time comes from the host.
#include "Soak.h"
#include "fakes/Board.h"

static_assert(BufferSize==512 && LinkTimeout==1400, "review soak assumptions");
static uint32_t booted;

void bootBoard() {
    setup();
    booted=millis();
}

int boardLoop(uint32_t elapsed, const uint8_t *input, int count, int panelLost,
              uint8_t *lcd, uint8_t *reply) {
    static int replies=0;
    now=booted+elapsed;
    if (count) Serial.input.append(reinterpret_cast<const char *>(input),count);
    if (panelLost && !Wire.fail) memset(Wire.ram,0xaa,BufferSize);
    Wire.fail=panelLost;
    loop();
    memcpy(lcd,Wire.ram,BufferSize);
    if (Serial.replies==replies) return 0;
    replies=Serial.replies;
    assert(Serial.last.size()==39);
    memcpy(reply,Serial.last.data(),39);
    return 39;
}

void expectedLCD(const SoakActor *actors, int count, uint8_t *lcd) {
    assert(count>=0 && count<=Capacity);
    Snapshot frame{};
    frame.count=count;
    for (int i=0;i<count;++i) {
        const SoakActor &a=actors[i];
        frame.actors[i]={a.id,Role(a.role),a.look,Move(a.move),a.frame,a.duration,a.x,a.y};
    }
    render(frame,lcd);
}
