#pragma once

#include "Pocket.h"
#include <stddef.h>

namespace pocket {
constexpr uint32_t LinkTimeout = 1400;  // milliseconds
constexpr size_t MaxPayload = 32 + Capacity * 10;

// '@' starts a new frame even after an interrupted transfer or ROM boot log.
// An ASCII envelope keeps a development board readable in a serial monitor.
uint16_t crcStep(uint16_t crc, uint8_t byte);
size_t heartbeat(char *out, uint32_t challenge, uint32_t session, uint32_t sequence,
                 uint8_t screen, uint8_t presses);

class Receiver {
public:
    void start(uint32_t challenge);
    bool receive(char byte, uint32_t now);
    bool expired(uint32_t now) const;
    bool updateNeeded() const { return incompatible; }
    uint32_t challenge() const { return nonce; }
    uint32_t session() const { return bound; }
    uint32_t sequence() const { return last.sequence; }
    Snapshot sample(uint32_t now) const;
private:
    uint8_t bytes[MaxPayload+2] = {};
    int length = -1;
    uint32_t nonce = 0, bound = 0, arrival = 0;
    Snapshot last = {};
    bool incompatible = false;
    bool accept(uint32_t now);
};
}  // namespace pocket
