"""Repack complete sprite banks for fast random access with macOS Compression."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import zlib

import brotli
import numpy as np
from archive import dump

# A page fits a handful of neighbouring full-size characters. No full bank
# needs to be expanded to answer a single click or draw one pose.
PAGE = 1024 * 1024
SCHEMA = 2
DIRECT = 246
COLORS = DIRECT + 8*256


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


def encode(source, target, quality=6):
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

    def indexed(pixels,w,h):
        # Pair adjacent rows in column order to keep repeated 2x2 details
        # together. An odd-height tile stays in its original row order.
        if h%2==0:
            pixels = pixels.reshape(h//2,2,w).transpose(0,2,1).ravel()
        rgb = color(pixels)
        alpha = (pixels>>24).astype('u1')
        ranks = lookup[rgb]
        # 0 is the exact transparent bin centre. Other invisible colours
        # must survive too, so preserve them with the other exceptions.
        clear = pixels==0x00040404
        rare = ((alpha!=255) | (ranks>=COLORS)) & ~clear
        extended = (ranks>=DIRECT) & (ranks<COLORS) & (alpha==255)
        codes = (ranks+1).astype('u1')
        codes[clear] = 0
        codes[rare] = 255
        # 1..246 index opaque colours directly. 247..254 supply the high
        # bits of an extended index, with one low byte per extended pixel.
        extra = ranks[extended]-DIRECT
        codes[extended] = DIRECT+1+(extra>>8).astype('u1')
        opacity = alpha[rare].tobytes()
        return (b'\2'+len(opacity).to_bytes(4,'little')+codes.tobytes()+
                opacity+rgb[rare].astype('<u2').tobytes()+extra.astype('u1').tobytes())

    # ink.render uses five bits per colour channel, centred in each bin.
    # Check this for every tile. Composites and hand-inked scenes can use
    # arbitrary RGBA and are stored verbatim instead.
    frequency = np.zeros(32768,dtype=np.int64)
    for i in range(0,len(blocks),max(1,len(blocks)//80)):
        _,pixels = read(i)
        frequency += np.bincount(color(pixels[pixels>>24==255]),minlength=len(frequency))
    palette = np.argsort(-frequency,kind='stable')[:COLORS]
    lookup = np.full(len(frequency),COLORS,np.uint16)
    lookup[palette] = np.arange(COLORS,dtype=np.uint16)
    entries = [None]*len(blocks)
    pages = []
    page = bytearray()
    budget = 0
    target.mkdir(parents=True,exist_ok=True)
    with (target/'poses.bin').open('wb') as f:
        def flush():
            if not page:
                return
            payload = brotli.compress(bytes(page), quality=quality)
            pages.append([f.tell(),len(payload),len(page)])
            f.write(payload)
            page.clear()

        for i in order(source,len(blocks)):
            raw,pixels = read(i)
            _,_,w,h = blocks[i]
            if np.all((pixels & 0x070707)==0x040404):
                tile = indexed(pixels,w,h)
            else:
                tile = b'\0'+raw
            # Keep roughly the same number of poses per cold read as v1,
            # even when the new representation uses half as many bytes.
            cost = max(len(tile),2*w*h+1)
            if len(tile)>PAGE:
                raise ValueError(f'Tile exceeds the page limit: {source} {i}')
            if budget+cost > PAGE:
                flush()
                budget = 0
            entries[i] = [len(pages),len(page),w,h]
            page.extend(tile)
            budget += cost
        flush()
    dump(target/'index.json',entries)
    dump(target/'pages.json',dict(version=SCHEMA,palette=palette.tolist(),pages=pages))


def pack(job):
    source,target,quality = job
    # Keep incremental builds cheap. A changed layer or encoder invalidates
    # its bank independently. The build omits the stamp from the signed app.
    digest = hashlib.sha256(Path(__file__).read_bytes())
    digest.update(bytes([quality]))
    for name in ('poses.bin','index.json','tracks.json'):
        if (source/name).exists():
            digest.update((source/name).read_bytes())
    stamp = target/'.packed'
    if (stamp.exists() and stamp.read_text()==digest.hexdigest() and
            all((target/n).is_file() for n in ('poses.bin','index.json','pages.json'))):
        return
    encode(source,target,quality)
    stamp.write_text(digest.hexdigest())
    print('Packed',target,flush=True)


def compact(source,target,release=False):
    if source.resolve()==target.resolve():
        raise ValueError('Choose a separate destination')
    shutil.copytree(source,target,dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('poses.bin','index.json','.DS_Store'))
    quality = 10 if release else 6
    jobs = [(p.parent,target/p.parent.relative_to(source),quality) for p in sorted(source.rglob('poses.bin'))]
    with ProcessPoolExecutor(max_workers=min(6,os.cpu_count() or 2)) as pool:
        list(pool.map(pack,jobs))


if __name__ == '__main__':
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,nargs='?',default=base/'Generated')
    parser.add_argument('target',type=Path,nargs='?',default=base.parent/'Resources')
    parser.add_argument('--release',action='store_true',help='Use slower Brotli quality 10 for distribution')
    args = parser.parse_args()
    compact(args.source.resolve(),args.target.resolve(),args.release)
