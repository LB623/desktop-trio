#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// The host supplies just the intended actors, independent of serial framing.
typedef struct {
    uint8_t id, role, look, move, x, y;
    uint16_t frame, duration;
} SoakActor;

void bootBoard(void);
int boardLoop(uint32_t elapsed, const uint8_t *input, int count, int panelLost,
              uint8_t *lcd, uint8_t *heartbeat);
void expectedLCD(const SoakActor *actors, int count, uint8_t *lcd);

#ifdef __cplusplus
}
#endif
