"""Small paired banks for exercising replacement between two costume loads."""
import json
from pathlib import Path
import struct
import sys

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
