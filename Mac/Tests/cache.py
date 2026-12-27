"""Small paired banks for exercising replacement between two costume loads."""
import json
import os
from pathlib import Path
import struct
import sys
import zlib

import brotli

work = Path(sys.argv[1])
for version in (3, 4):
    root = work / f'v{version}'
    classic, night = (root / 'Toys' / name for name in ('dali', 'night'))
    classic.mkdir(parents=True)
    night.mkdir()
    day, dark = bytes([0, 1, 2, 15]), bytes([3, 4, 5, 16])
    if version == 3:
        palette = [0] * 8414
        page = b'\4' + day + dark
    else:
        palette = []
        table = root / 'Characters/dali/neighbors.bin'
        table.parent.mkdir(parents=True)
        table.write_bytes(struct.pack('<4sIII', b'NBR4', 2, 1, 1) + day + dark + bytes(256))
        page = struct.pack('<BII', 5, 0, 0) + b'\x80'
    data = brotli.compress(page)
    # Keep space to move the page by one byte without exceeding the file.
    (classic / 'poses.bin').write_bytes(data + b'\0')
    for lane, folder in enumerate((classic, night)):
        header = dict(version=version, lane=lane, pages=[[0, len(data), len(page)]], palette=palette)
        (folder / 'pages.json').write_text(json.dumps(header))
        (folder / 'index.json').write_text('[[0,0,1,1]]')

# Two shared pages, then one local page at the same offset as the first.
# Distinct literals and alpha values catch wrong-file and wrong-lane reads.
root = work / 'v5'
book = root / 'Characters/dali/neighbors.bin'
book.parent.mkdir(parents=True)
book.write_bytes(table.read_bytes())


def literal(x):
    return struct.pack('<BIIB8B', 5, 0, 1, 255, x, 0, 1, 15, x, 2, 3, 16)


def write_bank(folder, values):
    folder.mkdir(parents=True)
    pages = []
    with (folder / 'poses.bin').open('wb') as stream:
        for x in values:
            raw = literal(x)
            buf = brotli.compress(raw)
            pages.append([stream.tell(), len(buf), len(raw)])
            stream.write(buf)
    return pages


source = root / 'Toys/dali'
pages = write_bank(source, (41, 42, 43))
header = dict(version=4, lane=0, pages=pages, palette=[])
(source / 'pages.json').write_text(json.dumps(header))
(source / 'index.json').write_text('[[0,0,1,1],[1,0,1,1],[2,0,1,1]]')
classic = root / 'Visits/dali/send'
night = root / 'Visits/night/send'
local = write_bank(classic, (44,))
night.mkdir(parents=True)
for lane, folder in enumerate((classic, night)):
    header = dict(version=5, lane=lane, shared=2, pages=pages[::2] + local, palette=[])
    (folder / 'pages.json').write_text(json.dumps(header))
    (folder / 'index.json').write_bytes((source / 'index.json').read_bytes())

# Low pairs are read first. One odd-width tile crosses the packed byte
# boundary, including a literal whose transparent RGB must be preserved.
root = work / 'v6'
book = root / 'Characters/dali/neighbors.bin'
book.parent.mkdir(parents=True)
book.write_bytes(table.read_bytes())
tile = struct.pack('<BIII', 6, 0, 1, 2) + bytes([228, 3, 128, 255]) + day + dark
fixtures = [
    tile,
    bytes([5]) + tile[1:],                    # wrong tag
    tile[:9] + struct.pack('<I', 9) + tile[13:],
    tile[:14] + bytes([7]) + tile[15:],       # nonzero padding
    tile[:15] + bytes([2]) + tile[16:],       # overlong symbol
    tile[:14] + bytes([0]) + tile[15:],       # unused escape
    tile[:-1],                                # truncated literal
    tile[:1] + bytes([1]) + tile[2:],         # extended count
]
path = root / 'Toys/dali/Pickup'
path.mkdir(parents=True)
pages = []
with (path/'poses.bin').open('wb') as stream:
    for raw in fixtures:
        compressed = brotli.compress(raw)
        pages.append([stream.tell(), len(compressed), len(raw)])
        stream.write(compressed)
for lane, name in enumerate(('dali', 'night')):
    folder = root/'Toys'/name/'Pickup'
    folder.mkdir(parents=True, exist_ok=True)
    header = dict(version=6, lane=lane, pages=pages, palette=[])
    (folder/'pages.json').write_text(json.dumps(header))
    (folder/'index.json').write_text(json.dumps([[i, 0, 5, 1] for i in range(len(pages))]))

# The two v7 lanes share the page but point to distinct records. Literal
# fixtures test the record boundaries without storing any character art.
root = work / 'v7'
page = bytearray()
entries = [[], []]
for lane, pixel in enumerate((day, dark)):
    body = bytes(12) + pixel
    for i, case in enumerate(('ok', 'lane', 'id', 'crc', 'length', 'pixels', 'ok')):
        entries[lane].append([0, len(page), 1, 1])
        ident = (0 if case == 'id' else i) | ((lane ^ (case == 'lane')) << 31)
        seed = (ident*2654435761 ^ (1 << 16) ^ 1) & 0xffffffff
        payload = body + (pixel if case == 'pixels' else b'')
        crc = zlib.crc32(payload, seed) ^ (case == 'crc')
        size = 19 if case == 'length' else 8 + len(payload)
        page.extend(struct.pack('<II', size, crc) + payload)
compressed = brotli.compress(bytes(page))
for lane, name in enumerate(('dali', 'night')):
    folder = root/'Toys'/name
    folder.mkdir(parents=True)
    header = dict(version=7, lane=lane, pages=[[0,len(compressed),len(page)]], palette=[])
    (folder/'poses.bin').write_bytes(b'' if lane else compressed)
    (folder/'pages.json').write_text(json.dumps(header))
    (folder/'index.json').write_text(json.dumps(entries[lane]))


# A v8 page is a mix of verbatim v7 records and short copy recipes. Use
# literal pixels rather than the encoder, so errors cannot cancel out.
def v7_record(i, pixels, lane=0, w=32, h=1):
    payload = bytes(12) + pixels
    seed = ((i | (lane << 31))*2654435761 ^ (w << 16) ^ h) & 0xffffffff
    return struct.pack('<II', len(payload)+8, zlib.crc32(payload, seed)) + payload


def span(data=b'', count=0, source=0):
    return struct.pack('<HHI', len(data), count, source) + data


def recipe(body, size=148):
    return struct.pack('<II', 0x80000000 | (8+len(body)), size) + body


def write_segments(folder, chunks, indices):
    pages = []
    packed = bytearray()
    for chunk in chunks:
        data = brotli.compress(bytes(chunk))
        pages.append([len(packed), len(data), len(chunk)])
        packed.extend(data)
    for lane, index in enumerate(indices):
        path = folder if len(indices) == 1 else folder/'Toys'/('dali','night')[lane]
        path.mkdir(parents=True)
        sheet = dict(version=8, pages=pages, palette=[])
        if len(indices) == 2:
            sheet['lane'] = lane
        (path/'poses.bin').write_bytes(b'' if lane else packed)
        (path/'pages.json').write_text(json.dumps(sheet))
        (path/'index.json').write_text(json.dumps(index))


root = work/'v8'
chunks = [bytearray() for _ in range(3)]
indices = [[], []]
expected = [[], []]


def append(lane, page, body, pixels, w=32, h=1):
    indices[lane].append([page, len(chunks[page]), w, h])
    chunks[page].extend(body)
    expected[lane].append(pixels)


for lane, pixel in enumerate((day, dark)):
    append(lane, 0, v7_record(0, pixel*32, lane), pixel*32)
for lane, pixel in enumerate((day, dark)):
    start = indices[lane][0][1]
    for i in range(1, 5):
        pixels = ((dark, day)[lane] if i == 3 else pixel)*32
        record = v7_record(i, pixels, lane)
        if i == 1:
            body = span(record[:8], 140, start+8)
        elif i == 2:
            # Minimum copy, unaligned interior and final literal.
            body = span(record[:9], 16, start+9) + span(record[25:27], 117, start+27) + span(record[144:])
        elif i == 3:
            body = span(record[:8], 140, indices[1-lane][0][1]+8)
        else:
            body = span(record[:115], 33, start+115)  # exactly 17 bytes saved
        append(lane, 0, recipe(body), pixels)

    # The entire next record fits in a previous image. The last tile on
    # page 1 has only 16 bytes available, so a v7 minimum would reject it.
    nested = v7_record(6, pixel*32, lane)
    start = len(chunks[1])
    append(lane, 1, v7_record(5, nested, lane, 37), nested, 37)
    append(lane, 1, recipe(span(b'', 148, start+20)), pixel*32)

    pixels = pixel*(256*128)
    start = len(chunks[2])
    append(lane, 2, v7_record(7, pixels, lane, 256, 128), pixels, 256, 128)
    record = v7_record(8, pixels, lane, 256, 128)
    body = span(record[:65535], 65535, start+65535) + span(record[131070:])
    append(lane, 2, recipe(body, len(record)), pixels, 256, 128)
write_segments(root, chunks, indices)

anchor, target, last = (v7_record(i, day*32) for i in range(3))


def damaged(name, bad, prefix=anchor, offset=None, separate=False):
    # A bad tile with intact outer framing must not poison its neighbours.
    if separate:
        parts = [anchor, bad, last]
        rows = [[i, 0, 32, 1] for i in range(3)]
    else:
        parts = [prefix + bad + last]
        rows = [[0, p, 32, 1] for p in (0, len(prefix) if offset is None else offset, len(prefix)+len(bad))]
    write_segments(root/'damaged'/name, parts, [rows])


valid = span(target[:8], 140, 8)
damaged('self', recipe(span(target[:84], 64, len(anchor)+36)))
damaged('future', recipe(span(target[:8], 140, len(anchor)+24+8)))
damaged('outside', recipe(span(target[:8], 140, 0xffffffff)))
damaged('previous-page', recipe(valid), separate=True)
# These two records reconstruct correct bytes and CRC if the copy's
# source is checked against the page alone instead of one literal tile.
prior = recipe(span(last[:64], 84, 64))
damaged('chain', recipe(span(target[:8], 56, len(anchor)+24) + span(b'', 84, 64)), anchor+prior)
cross = v7_record(1, anchor[-12:]+last[:116])
damaged('crossing', recipe(span(cross[:20], 128, len(anchor)-12)), anchor+last)
damaged('interior', b'', anchor+v7_record(3, target, w=37), len(anchor)+20)
damaged('short-copy', recipe(span(target[:8], 15, 8) + span(b'', 125, 23)))
damaged('no-progress', recipe(span()+valid))
damaged('literal-middle', recipe(span(target[:8])+span(b'', 140, 8)))
damaged('literal-source', recipe(span(target[:8], 136, 8)+span(target[-4:], 0, 1)))
damaged('tail', recipe(valid+b'\0'))
damaged('literal-size', recipe(struct.pack('<HHI', 9, 140, 8)+target[:8]))
damaged('short-output', recipe(valid, 149))
damaged('overflow', recipe(valid, 147))
damaged('limit', recipe(valid, 2097153))
damaged('no-savings', recipe(span(target[:116], 32, 116)))
damaged('extra-output', recipe(valid+span(day), 152))
damaged('framing', struct.pack('<II', 0x8000000f, 148)+bytes(8), separate=True)
damaged('truncated', recipe(valid)[:-1], separate=True)
damaged('bad-id', recipe(span(last[:8], 140, 8)))
damaged('bad-lane', recipe(span(v7_record(1, day*32, 1)[:8], 140, 8)))
damaged('bad-grid', recipe(span(v7_record(1, day*32, w=16, h=2)[:8], 140, 8)))
damaged('bad-crc', recipe(span(target[:7]+bytes([target[7]^1]), 140, 8)))
# Valid framing and CRC, but wrong literal pixel count. TrioReplay must
# still validate the restored v7 record before accepting a v8 tile.
wrong = v7_record(1, day*33)
damaged('bad-pixels', recipe(span(wrong[:8], 140, 8)+span(day), 152))

if os.environ.get('TRIO_INK_LIBRARY'):
    from bank import reader
    for lane, name in enumerate(('dali', 'night')):
        read = reader(root/'Toys'/name)
        for i in reversed(range(len(expected[lane]))):
            assert read(i).tobytes() == expected[lane][i]
    for folder in (root/'damaged').iterdir():
        read = reader(folder)
        assert read(2).tobytes() == day*32
        try:
            read(1)
        except ValueError:
            pass
        else:
            raise AssertionError(f'Accepted damaged v8 tile: {folder.name}')
        assert read(0).tobytes() == day*32
    print('PASS independent Python v8 page boundaries, spans and replay')
