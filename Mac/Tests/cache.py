"""Small paired banks for exercising replacement between two costume loads."""
import json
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
