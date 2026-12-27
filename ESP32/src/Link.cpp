#include "Link.h"

namespace pocket {
namespace {
const char digits[] = "0123456789ABCDEF";
int value(char c) {
    if (c >= '0' && c <= '9') return c-'0';
    if (c >= 'A' && c <= 'F') return c-'A'+10;
    return -1;
}
void putHex(char *&p, uint8_t b) {
    *p++ = digits[b>>4];
    *p++ = digits[b&15];
}
struct Reader {
    const uint8_t *p;
    uint8_t u8() { return *p++; }
    uint16_t u16() {
        uint16_t lo = u8();
        return lo | uint16_t(u8()) << 8;
    }
    uint32_t u32() {
        uint32_t lo = u16();
        return lo | uint32_t(u16()) << 16;
    }
};
uint16_t advance(uint16_t frame, uint16_t duration, int steps) {
    if (duration == 0) return frame;
    const int next = int(frame) + steps;
    return next < 0 ? 0 : (next >= duration ? duration-1 : next);
}
}  // namespace

uint16_t crcStep(uint16_t crc, uint8_t b) {
    crc ^= uint16_t(b) << 8;
    for (int i = 0; i < 8; ++i)
        crc = (crc & 0x8000) ? (crc << 1) ^ 0x1021 : crc << 1;
    return crc;
}

// 39 bytes including the terminating LF. All integers use little-endian order.
static size_t report(char *out, char type, uint8_t version, uint8_t features,
                     uint32_t nonce, uint32_t session, uint32_t sequence, uint8_t a, uint8_t b) {
    char *p = out;
    *p++ = '@';
    *p++ = type;
    uint16_t crc = crcStep(0xffff, type);
    auto put = [&](uint8_t b) { crc = crcStep(crc,b); putHex(p,b); };
    auto word = [&](uint32_t n) {
        for (int i = 0; i < 4; ++i) put(n >> (i*8));
    };
    put(version); put(features); word(nonce); word(session); word(sequence);
    put(a); put(b);
    putHex(p,crc>>8); putHex(p,crc);
    *p++ = '\n';
    return size_t(p-out);
}

size_t heartbeat(char *out, uint32_t nonce, uint32_t session, uint32_t sequence,
                 uint8_t screen, uint8_t presses) {
    return report(out,'H',Protocol,Artwork,nonce,session,sequence,screen,presses);
}

size_t accessory(char *out, uint32_t nonce, uint32_t session, uint32_t sequence,
                 uint8_t capabilities, bool covered, uint8_t counter) {
    return report(out,'A',1,capabilities,nonce,session,sequence,covered,counter);
}

void Receiver::start(uint32_t challenge) {
    nonce = challenge ? challenge : 1;
    bound = 0;
    length = -1;
    incompatible = false;
    offerLamp(false);
    offerPortrait(false);
    last = {};
}

bool Receiver::receive(char c, uint32_t now) {
    if (c == '@') {
        if (length >= 0) { pending = {}; portrait = {}; }
        length = 0;
        return false;
    }
    if (length < 0) return false;
    if (!length) {
        kind = c;
        length = c == 'S' || c == 'L' || c == 'P' ? 1 : -1;
        if (c != 'S') pending = {};
        if (c != 'S' && c != 'L') portrait = {};
        return false;
    }
    if (c == '\n') {
        bool ok = accept(now);
        if (kind == 'S') { pending = {}; portrait = {}; }
        length = -1;
        return ok;
    }
    const int digit = value(c);
    const size_t i = (length-1)/2;
    if (digit < 0 || i >= sizeof(bytes)) { pending = {}; portrait = {}; length = -1; return false; }
    if (length & 1) bytes[i] = digit << 4;
    else bytes[i] |= digit;
    ++length;
    return false;
}

bool Receiver::accept(uint32_t now) {
    if ((length & 1) == 0) return false;
    const int n = (length-1)/2 - 2;
    if (kind == 'L' ? n != 16 : kind == 'P' ? n != 53 : n < 30) return false;
    uint16_t crc = crcStep(0xffff,kind);
    for (int i=0; i<n; ++i) crc = crcStep(crc,bytes[i]);
    if (bytes[n] != (crc>>8) || bytes[n+1] != (crc&255)) return false;

    Reader src{bytes};
    if (kind == 'P') {
        if (!portraitOffered || !bound || incompatible || expired(now) || src.u8()!=1 ||
            src.u32()!=nonce || src.u32()!=bound) return false;
        portraitSeq=src.u32();
        portraitAt=now;
        for (uint8_t &b:portrait.rows) b=src.u8();
        portrait.ready=true;
        return false;
    }
    if (kind == 'L') {
        // A prefix never binds a session, advances the sequence or renews
        // the watchdog. Commit only with the matching, valid S snapshot.
        if (!offered || !bound || incompatible || expired(now) || src.u8()!=1 ||
            src.u32()!=nonce || src.u32()!=bound) return false;
        pendingSeq=src.u32();
        pendingAt=now;
        pending={src.u8(),src.u8(),src.u8()};
        return false;
    }
    const uint8_t protocol = src.u8(), art = src.u8();
    Snapshot s{};
    s.challenge = src.u32(); s.session = src.u32();
    s.sequence = src.u32(); s.tick = src.u32();
    if (!nonce || s.challenge != nonce || !s.session ||
        (bound && (s.session != bound || int32_t(s.sequence-last.sequence) <= 0 ||
                   int32_t(s.tick-last.tick) < 0 || expired(now)))) return false;
    if (protocol != Protocol || art != Artwork) { incompatible = true; return false; }
    s.flags = src.u8(); s.scene = Scene(src.u8());
    s.frame = src.u16(); s.duration = src.u16(); s.focus = src.u8();
    s.prop = Prop(src.u8()); s.owners = src.u8(); s.x = src.u8(); s.y = src.u8();
    s.count = src.u8();
    if (s.count > Capacity || n != 30+10*s.count || s.flags > 63 ||
        s.scene > Scene::Hatch || s.prop > Prop::Plane || (s.owners >> s.count) ||
        s.x >= Width || s.y >= Height || (s.duration && s.frame >= s.duration))
        return false;
    bool found = !s.focus;
    for (int i=0; i<s.count; ++i) {
        Actor &a = s.actors[i];
        a.id = src.u8(); a.role = Role(src.u8()); a.look = src.u8();
        a.move = Move(src.u8()); a.frame = src.u16(); a.duration = src.u16();
        a.x = src.u8(); a.y = src.u8();
        if (!a.id || a.role > Role::Seal || a.look > 63 || a.move > Move::Cheer ||
            a.x >= Width || a.y >= Height || (a.duration && a.frame >= a.duration))
            return false;
        for (int j=0; j<i; ++j) if (s.actors[j].id == a.id) return false;
        found |= s.focus == a.id;
    }
    if (!found) return false;
    if (!s.hasPortraitSeat()) offerPortrait(false);
    else if (portrait.ready && portraitSeq==s.sequence && now-portraitAt<=100)
        s.portrait=portrait;
    if (s.flags & Hidden) offerLamp(false);
    current = s.count && !(s.flags & Hidden) && pendingSeq==s.sequence && now-pendingAt<=100
                ? pending : RGB{};
    arrival = now;
    incompatible = false;
    bound = s.session;
    last = s;
    return true;
}

bool Receiver::expired(uint32_t now) const {
    return bound && now-arrival >= LinkTimeout;
}

Snapshot Receiver::sample(uint32_t now) const {
    if (!bound || incompatible || expired(now)) {
        Snapshot empty{};
        empty.flags = Hidden;
        return empty;
    }
    Snapshot s = last;
    // Interpolate within a received beat. Never invent a transition, a
    // collision or a new participant while the next snapshot is missing.
    uint32_t age = now-arrival;
    if (age > 100) age = 100;
    const int step = int(age * ((s.flags & Slow) ? 30 : 60) / 1000);
    s.tick += step;
    s.frame = advance(s.frame, s.duration, (s.flags & Reverse) ? -step : step);
    for (int i=0; i<s.count; ++i) {
        Actor &a = s.actors[i];
        if (!(a.look & Paused))
            a.frame = advance(a.frame,a.duration,int(age * ((a.look & HalfSpeed) ? 30 : 60) / 1000));
    }
    return s;
}
}  // namespace pocket
