// Offline only. Replace a verbatim span with its start in a previous
// literal tile on the same page. No chained copies or palette changes.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <new>

namespace {
using Byte = uint8_t;
using Word = uint32_t;
constexpr Word ways = 4;
constexpr Word minimum = 16;
constexpr Word maxSize = 2097152;
struct Span { Word offset, length; };

uint64_t read64(const Byte *p) {
    uint64_t word;
    std::memcpy(&word, p, sizeof(word));
    return word;
}

struct Index {
    Span rows[131072][ways];
    Span *bucket(const Byte *p) {
        return rows[(read64(p) * UINT64_C(0x9e3779b97f4a7c15)) >> 47];
    }
    void remember(const Byte *p, Word offset, Word size) {
        for (Word i = 0; i + minimum <= size; ++i) {
            auto *cell = bucket(p+i);
            std::memmove(cell+1, cell, sizeof(Span)*(ways-1));
            cell[0] = {offset+i, size-i};
        }
    }
    Span match(const Byte *page, const Byte *p, Word remaining) {
        Span best = {0, 0};
        if (remaining < minimum) return best;
        auto *cell = bucket(p);
        for (Word i = 0; i < ways && cell[i].length; ++i) {
            const Span h = cell[i];
            const Byte *q = page+h.offset;
            const Word end = std::min<Word>(65535, std::min(h.length, remaining));
            if (end <= best.length || read64(p) != read64(q)) continue;
            Word n = 8;
            while (n+8 <= end && read64(p+n) == read64(q+n)) n += 8;
            while (n < end && p[n] == q[n]) ++n;
            if (n >= minimum && n > best.length) best = {h.offset, n};
        }
        return best;
    }
};
void put(Byte *p, Word v) {
    for (int k = 0; k < 4; ++k) p[k] = Byte(v >> (8*k));
}
}

extern "C" void *TrioIndexCreate() { return new (std::nothrow) Index{}; }
extern "C" void TrioIndexClear(void *index) { std::memset(index, 0, sizeof(Index)); }
extern "C" void TrioIndexFree(void *index) { delete static_cast<Index *>(index); }

// Every transformed record can be expanded without decoding a second
// tile. Keep raw records as anchors whenever the recipe is not smaller.
extern "C" Word TrioAppend(void *index, const Byte *p, Word size, Byte *page, Word start, Word capacity) {
    if (!index || !p || !page || size < 20 || size > maxSize || start > capacity || size > capacity-start)
        return 0;
    auto &table = *static_cast<Index *>(index);
    Byte *out = page+start;
    Word src = 0, literal = 0, pos = 8;
    while (src < size) {
        const Span match = table.match(page, p+src, size-src);
        if (!match.length && src+1 < size) { ++src; continue; }
        if (!match.length) ++src;
        Word n = src-literal;
        if (n > 65535 || pos+8+n >= size) { pos = size; break; }
        put(out+pos, n | (match.length<<16));
        put(out+pos+4, match.offset);
        std::memcpy(out+pos+8, p+literal, n);
        pos += 8+n;
        src += match.length;
        literal = src;
    }
    if (pos+16 >= size) {
        std::memcpy(out, p, size);
        table.remember(out, start, size);
        return size;
    }
    put(out, pos | 0x80000000u);
    put(out+4, size);
    return pos;
}
