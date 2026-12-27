#pragma once

#include <stdint.h>

// Shared by the board and the headless desktop preview. The wire layout
// is encoded field by field, never by copying a padded C++ struct.
namespace pocket {
constexpr uint8_t Protocol = 1, Artwork = 2;
constexpr int Width = 128, Height = 32, BufferSize = Width * Height / 8;
constexpr uint8_t Capacity = 6;  // Up to six legible silhouettes across 128 columns.

enum class Role : uint8_t { Guest, Dali, Aliu, Laojiao, Xiaoman, Bunny, Seal };
enum class Scene : uint8_t {
    Solo, Open, Deal, Caught, Work, Peek, Resume, Close, Fold, Nap, Rise,
    Interlude, Errand, Reach, Raise, Ride, Lower, Release, Hammer, Fan,
    Parcel, Evict, Cart, Haul, Stow, Hatch
};
enum class Move : uint8_t {
    Rest, Blink, Walk, Turn, Hop, Pat, Yawn, Watch, Nap, Wake, Grab, Drop,
    Hold, Lift, Type, Cinema, Coffee, Cell, Heat, Forge, Gum, Plane, Firefly,
    Throw, Catch, Cheer
};
enum class Prop : uint8_t { None, Table, Plans, Crate, Egg, Star, Bubble, Plane };
enum Flag : uint8_t { Hidden=1, Slow=2, Bonus=4, Seated=8, Reverse=16, FlightLeft=32 };
enum Look : uint8_t { Left=1, Night=2, Encore=4, Airborne=8, Paused=16, HalfSpeed=32 };

struct Actor {
    uint8_t id;     // Stable roster number, independent of character and seat.
    Role role;
    uint8_t look;
    Move move;
    uint16_t frame, duration;  // Zero-based frame and length in 60 Hz ticks.
    uint8_t x, y;              // Horizontal centre and boot baseline on the LCD.
};

struct Portrait {
    uint8_t rows[40]; // 16 by 20, top row first, most significant bit on the left.
    bool ready;
};

struct Snapshot {
    uint32_t challenge, session, sequence, tick;
    uint8_t flags;
    Scene scene;
    uint16_t frame, duration;
    uint8_t focus;                  // Actor ID, e.g. the chosen hatch parent.
    Prop prop;
    uint8_t owners;                 // Bit i attaches the prop to actors[i].
    uint8_t x, y;                   // Centre of a free prop, bottom centre of a box.
    uint8_t count;
    Actor actors[Capacity];
    Portrait portrait;
    bool hasPortraitSeat() const {
        if (flags & Hidden) return false;
        for (int i=0; i<count; ++i)
            if (actors[i].id==251 && actors[i].role==Role::Bunny) return true;
        return false;
    }
};

// Four 128-byte pages. Bit 0 is the top row of each page, 1 is dark ink.
// render writes the entire buffer. No framebuffer or font crosses the wire.
void render(const Snapshot &scene, uint8_t *pixels);
}  // namespace pocket
