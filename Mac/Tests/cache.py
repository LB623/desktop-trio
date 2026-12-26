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
