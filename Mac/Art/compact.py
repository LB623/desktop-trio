"""Repack complete sprite banks for fast random access with macOS Compression."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import shutil
import sys
import zlib

import brotli
import numpy as np
from archive import dump

# A page fits a handful of neighbouring full-size characters. No full bank
# needs to be expanded to answer a single click or draw one pose.
PAGE = 1024 * 1024
SCHEMA = 1


def order(folder, count):
    # A pickup interleaves eight different postures per starting frame.
    # Put like postures on the same page, without changing any sprite ID.
    if folder.name != 'Pickup':
        return range(count)
    tracks = json.loads((folder/'tracks.json').read_bytes())
    keys = {}
    for sequence in tracks.values():
        for frame in sequence:
            for j,step in enumerate(frame['steps']):
                for p in step['parts']:
                    keys.setdefault(p['id'],(j,p['name']))
    return sorted(range(count), key=keys.__getitem__)


def encode(source, target):
    blocks = json.loads((source/'index.json').read_bytes())
    data = (source/'poses.bin').read_bytes()
    masks = not (source/'order.json').exists()

    def read(i):
        start,n,w,h = blocks[i]
        end = start+n
        raw = zlib.decompress(data[start:end],-15)
        assert len(raw) == w*h*4
        pixels = np.frombuffer(raw,dtype='<u4')
        if masks:
            alpha = pixels >> 24
            mask = np.packbits(alpha>=16,bitorder='little').tobytes()
            assert data[end:end+len(mask)] == mask, (source,i)
        return raw,pixels

    def color(pixels):
        return ((pixels>>3)&31) | ((pixels>>6)&992) | ((pixels>>9)&31744)

    # ink.render uses five bits per colour channel, centred in each bin.
    # Check this for every tile. Composites and hand-inked scenes can use
    # arbitrary RGBA and are stored verbatim instead.
    frequency = np.zeros(32768,dtype=np.int64)
    for i in range(0,len(blocks),max(1,len(blocks)//80)):
        _,pixels = read(i)
        frequency += np.bincount(color(pixels),minlength=len(frequency))
    palette = np.argsort(-frequency,kind='stable')[:255]
    lookup = np.full(len(frequency),255,np.uint8)
    lookup[palette] = np.arange(255,dtype=np.uint8)
    entries = [None]*len(blocks)
    pages = []
    page = bytearray()
    target.mkdir(parents=True,exist_ok=True)
    with (target/'poses.bin').open('wb') as f:
        def flush():
            if not page:
                return
            payload = brotli.compress(bytes(page), quality=6)
            pages.append([f.tell(),len(payload),len(page)])
            f.write(payload)
            page.clear()

        for i in order(source,len(blocks)):
            raw,pixels = read(i)
            _,_,w,h = blocks[i]
            tile = b'\0'+raw
            if np.all((pixels & 0x070707)==0x040404):
                rgb = color(pixels)
                codes = lookup[rgb]
                opaque = (pixels>>24).astype('u1').tobytes()
                extra = rgb[codes==255].astype('<u2').tobytes()
                tile = b'\1'+codes.tobytes()+opaque+extra
            if len(page)+len(tile) > PAGE:
                flush()
            entries[i] = [len(pages),len(page),w,h]
            page.extend(tile)
        flush()
    dump(target/'index.json',entries)
    dump(target/'pages.json',dict(version=SCHEMA,palette=palette.tolist(),pages=pages))


def pack(pair):
    source,target = pair
    # Keep incremental builds cheap. A changed layer or encoder invalidates
    # its bank independently. The build omits the stamp from the signed app.
    digest = hashlib.sha256(Path(__file__).read_bytes())
    for name in ('poses.bin','index.json','tracks.json'):
        if (source/name).exists():
            digest.update((source/name).read_bytes())
    stamp = target/'.packed'
    if (stamp.exists() and stamp.read_text()==digest.hexdigest() and
            all((target/n).is_file() for n in ('poses.bin','index.json','pages.json'))):
        return
    encode(source,target)
    stamp.write_text(digest.hexdigest())
    print('Packed',target,flush=True)


def compact(source,target):
    if source.resolve()==target.resolve():
        raise ValueError('Choose a separate destination')
    shutil.copytree(source,target,dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('poses.bin','index.json','.DS_Store'))
    pairs = [(p.parent,target/p.parent.relative_to(source)) for p in sorted(source.rglob('poses.bin'))]
    with ProcessPoolExecutor(max_workers=min(6,os.cpu_count() or 2)) as pool:
        list(pool.map(pack,pairs))


if __name__ == '__main__':
    base = Path(__file__).resolve().parent
    src = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'Generated'
    dst = Path(sys.argv[2]).resolve() if len(sys.argv)>2 else base.parent/'Resources'
    compact(src,dst)
