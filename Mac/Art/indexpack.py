"""Fixed-width drawing indexes. Keep the source pose order and page offsets."""
import json
import struct
import zlib


def encode(rows, metadata):
    """Return IDX1 bytes for a v7/v8 pages.json, or None for over 256 pages."""
    sheet = json.loads(metadata)
    version, pages = sheet['version'], sheet['pages']
    if version not in (7,8) or not pages or not 0 < len(rows) < 2**31:
        raise ValueError('Invalid drawing index')
    minimum = 16 if version == 8 else 20
    previous_end = 0
    wide = len(pages) > 256
    data = bytearray()
    for page, offset, w, h in rows:
        if (any(type(n) is not int for n in (page, offset, w, h))
                or not 0 <= page < len(pages)
                or not 0 <= offset <= pages[page][2]-minimum
                or not pages[page][2] <= 2_097_152
                or not (1 <= w <= 640 and 1 <= h <= 420)
                or (page << 21) + offset < previous_end):
            raise ValueError('Invalid drawing index row')
        previous_end = (page << 21) + offset + minimum
        if not wide:
            word = (page << 40) | (offset << 19) | (w << 9) | h
            data.extend(word.to_bytes(6, 'little'))
    if wide:
        return None
    # Store like bytes together for the release ZIP. Every row is still
    # six direct reads, with no variable-length prefix or delta chain.
    payload = b''.join(data[i::6] for i in range(6))
    return struct.pack('<4sIII', b'IDX1', len(rows), zlib.crc32(metadata), zlib.crc32(payload)) + payload


def encode_index(folder, rows):
    """Call after writing pages.json in a fresh destination."""
    binary = encode(rows, (folder/'pages.json').read_bytes())
    if binary is None:
        with (folder/'index.json').open('x') as stream:
            json.dump(rows, stream, separators=(',', ':'))
    else:
        with (folder/'index.bin').open('xb') as stream:
            stream.write(binary)
