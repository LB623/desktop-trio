"""Lossless v4 colour tables. See Frames.swift for the matching tag-5 decoder."""
from collections import Counter
from functools import lru_cache
import hashlib
import struct

import numpy as np

# One symbol per pixel. The first 128 codes are relative to the previous
# colour. The next 32 and 95*256 extended entries address a global palette.
# Code 255 escapes to literal RGBA, including any non-zero invisible RGB.
LOCAL = 128
DIRECT = 160
COLORS = DIRECT-LOCAL + (255-DIRECT)*256
ROWS = 8192
MISSING = 65535


def join(planes,w,h):
    # A two-lane entry is a pair of complete RGBA pixels, not a blended colour.
    data = planes[0].astype('<u8')
    if len(planes)==2:
        data |= planes[1].astype('<u8')<<32
    return data.reshape(h,w)


def previous(ids):
    # In each row pair the top pixel follows its left neighbour. The
    # bottom pixel follows the top one. Every pair restarts at palette 0.
    before = np.roll(ids,1,axis=1)
    before[:,0] = 0
    before[1::2] = ids[:len(ids)//2*2:2]
    return before


def scan(values):
    h,w = values.shape
    rows = h-h%2
    pairs = values[:rows].reshape(rows//2,2,w).transpose(0,2,1).ravel()
    return np.concatenate((pairs,values[-1])) if h%2 else pairs


def frequencies(arrays):
    totals = Counter()
    for data in arrays:
        keys,counts = np.unique(data,return_counts=True)
        totals.update(dict(zip(keys.tolist(),counts.tolist())))
    # Explicit UInt64 keeps paired pixels with the high bit set exact.
    return np.fromiter(totals,dtype='<u8'),np.fromiter(totals.values(),dtype=np.int64)


def lookup(palette):
    order = palette.argsort()
    sorted_values = palette[order]
    def find(values):
        i = np.minimum(np.searchsorted(sorted_values,values),len(order)-1)
        return np.where(sorted_values[i]==values,order[i],MISSING).astype('uint32')
    return find


def train(samples,lanes):
    # Use the same deterministic sample twice. The first pass learns the
    # colours, the second counts only transitions that actually occur.
    colors,counts = frequencies(samples())
    palette = colors[np.lexsort((colors,-counts))[:COLORS]]
    find = lookup(palette)

    def transitions():
        for pixels in samples():
            ids = find(pixels)
            before = previous(ids)
            use = (before<ROWS) & (ids!=MISSING)
            yield (before[use]<<16) | ids[use]

    keys,counts = frequencies(transitions())
    keys = keys[np.lexsort((keys & 65535,-counts,keys>>16))]
    rows = keys>>16
    starts = np.r_[True,rows[1:]!=rows[:-1]]
    indices = np.arange(len(keys))
    columns = indices-np.maximum.accumulate(np.where(starts,indices,0))
    use = columns<LOCAL
    table = np.full((min(ROWS,len(palette)),LOCAL),MISSING,dtype='<u2')
    table[rows[use],columns[use]] = keys[use]&65535
    header = struct.pack('<4sIII',b'NBR4',lanes,len(palette),len(table))
    return header+palette.astype('<u4' if lanes==1 else '<u8').tobytes()+table.tobytes()


@lru_cache(4)
def encoder(path,digest):
    # Reuse the inverse lookup in each worker. Only the smaller forward
    # table is shipped, in one shared file per character.
    raw = path.read_bytes()
    if hashlib.sha256(raw).digest()!=digest:
        raise ValueError(f'Changed colour table: {path}')
    magic,lanes,count,rows = struct.unpack_from('<4sIII',raw)
    assert magic==b'NBR4' and lanes in (1,2)
    palette = np.frombuffer(raw,'<u4' if lanes==1 else '<u8',count,16)
    find = lookup(palette)
    table = np.frombuffer(raw,'<u2',offset=16+4*count*lanes).reshape(rows,LOCAL)
    row,column = np.nonzero(table!=MISSING)
    keys = (row.astype('uint32')<<16) | table[row,column]
    order = keys.argsort()
    keys = keys[order]
    codes = column[order].astype('uint32')

    def encode(planes,w,h):
        assert len(planes)==lanes
        pixels = join(planes,w,h)
        ids = find(pixels)
        keys_here = (previous(ids)<<16) | ids
        symbols = ids+LOCAL
        if len(keys):
            i = np.minimum(np.searchsorted(keys,keys_here),len(keys)-1)
            symbols = np.where(keys[i]==keys_here,codes[i],symbols)
        symbols = scan(symbols)
        literal = symbols==MISSING+LOCAL
        extended = (symbols>=DIRECT) & ~literal
        extra = symbols[extended]-DIRECT
        symbols[extended] = DIRECT+(extra>>8)
        symbols[literal] = 255
        tail = scan(pixels)[literal].astype('<u4' if lanes==1 else '<u8')
        header = struct.pack('<BII',5,len(extra),len(tail))
        return header+symbols.astype('u1').tobytes()+extra.astype('u1').tobytes()+tail.tobytes()

    return encode
