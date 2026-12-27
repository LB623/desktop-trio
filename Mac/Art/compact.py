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
import neighbors

# A page fits a handful of neighbouring full-size characters. No full bank
# needs to be expanded to answer a single click or draw one pose.
PAGE = 1024 * 1024
# A more expensive source page can undo the benefit of small pickup pages.
SHARED_READ_SLACK = 32 * 1024


def partners(root):
    # Only these outfits share a rig. No resource file carries a path.
    for classic,night in [('dali','night'),('xiaoman','star'),('aliu','indigo'),('laojiao','ember')]:
        skins = root/'Characters'/classic/'Skins'
        yield skins/'classic',skins/'night'
        for suffix in ('','Pickup'):
            yield root/'Toys'/classic/suffix,root/'Toys'/night/suffix
            for name in ('type','cinema','heat','cell','coffee'):
                yield root/'Moments'/classic/name/suffix,root/'Moments'/night/name/suffix
            if classic in ('dali','xiaoman'):
                for name in ('send' if classic=='xiaoman' else 'catch','reply'):
                    yield root/'Lantern'/classic/name/suffix,root/'Lantern'/night/name/suffix
            if classic!='xiaoman':
                for name in ('send','catch','reply'):
                    yield root/'Visits'/classic/name/suffix,root/'Visits'/night/name/suffix
        if classic!='xiaoman':
            for group in ('Events','Show','Hatch'):
                yield root/group/classic,root/group/night


def shared_sources(root):
    # Those clips start with an existing performance. Only the listed
    # pairs can share pages, and a source is never itself a consumer.
    for suffix in ('','Pickup'):
        for role in ('dali','aliu','laojiao'):
            yield root/'Visits'/role/'send'/suffix,root/'Toys'/role/suffix
        for group in ('Visits','Lantern'):
            base = root/group/'dali'
            yield base/'reply'/suffix,base/'catch'/suffix


def shared_tiles(folder,version):
    # Same dimensions, same pair of costumes, same colour table and
    # byte-identical tiles, including the literal RGBA exceptions.
    sheet = json.loads((folder/'pages.json').read_bytes())
    assert sheet['version']==version and sheet['lane']==0 and 'shared' not in sheet
    pages = sheet['pages']
    blocks = [[] for _ in pages]
    for pg,start,w,h in json.loads((folder/'index.json').read_bytes()):
        blocks[pg].append((start,w,h))
    tiles = {}
    with (folder/'poses.bin').open('rb') as poses:
        for pg,(offset,n,size) in enumerate(pages):
            poses.seek(offset)
            raw = brotli.decompress(poses.read(n))
            assert len(raw)==size
            end = size
            for start,w,h in sorted(blocks[pg],reverse=True):
                tiles[w,h,raw[start:end]] = (pg,start,w,h)
                end = start
    return pages,tiles


def short_codes(tile,n):
    # Most predicted colours in a pickup are the first three neighbours.
    # Pack four codes per byte, low pair first. Code 3 reads a full symbol.
    # Preserve the order of extended palette entries and RGBA exceptions.
    assert tile[0]==5
    symbols = np.frombuffer(tile,'u1',n,9)
    codes = np.zeros((n+3)//4*4,'u1')
    np.minimum(symbols,3,out=codes[:n])
    a,b,c,d = codes.reshape(-1,4).T
    packed = a | (b<<2) | (c<<4) | (d<<6)
    full = symbols[symbols>=3].tobytes()
    return b'\6'+tile[1:9]+len(full).to_bytes(4,'little')+packed.tobytes()+full+tile[9+n:]


def compatible(a,b):
    # A change in deduplication or crop size must fall back to two v2 banks.
    name = 'order.json' if (a/'order.json').exists() else 'tracks.json'
    if not (b/name).is_file() or (a/name).read_bytes()!=(b/name).read_bytes():
        return False
    def sizes(folder):
        return [tile[2:] for tile in json.loads((folder/'index.json').read_bytes())]
    shapes = sizes(a)
    return shapes==sizes(b) and all(1+8*w*h<=PAGE for w,h in shapes)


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


class Original:
    def __init__(self,folder):
        self.folder = folder
        self.blocks = json.loads((folder/'index.json').read_bytes())
        self.data = (folder/'poses.bin').read_bytes()
        self.masks = not (folder/'order.json').exists()

    def read(self,i):
        start,n,w,h = self.blocks[i]
        end = start+n
        raw = zlib.decompress(self.data[start:end],-15)
        assert len(raw) == w*h*4
        pixels = np.frombuffer(raw,dtype='<u4')
        if self.masks:
            alpha = pixels >> 24
            mask = np.packbits(alpha>=16,bitorder='little').tobytes()
            assert self.data[end:end+len(mask)] == mask, (self.folder,i)
        return pixels


def color(pixels):
    return ((pixels>>3)&31) | ((pixels>>6)&992) | ((pixels>>9)&31744)


def palette_for(banks,slots):
    count = len(banks[0].blocks)
    samples = range(0,count,max(1,count//80))
    if len(banks)==1:
        frequency = np.zeros(32768,dtype=np.int64)
        for i in samples:
            pixels = banks[0].read(i)
            frequency += np.bincount(color(pixels[(pixels>>24)==255]),minlength=len(frequency))
        palette = np.argsort(-frequency,kind='stable')[:slots]
        lookup = np.full(len(frequency),slots,np.uint16)
        lookup[palette] = np.arange(slots,dtype=np.uint16)
        return palette,lookup.__getitem__

    # Count only observed pairs. A dense table of all possible pairs would
    # require 2^30 entries even for a bank with just a few thousand colours.
    pairs = []
    for i in samples:
        a,b = (bank.read(i) for bank in banks)
        solid = ((a>>24)==255) & ((b>>24)==255)
        pairs.append(color(a[solid]) | (color(b[solid])<<15))
    values,freq = np.unique(np.concatenate(pairs),return_counts=True)
    popular = values[np.argsort(-freq,kind='stable')[:slots]]
    palette = np.zeros(slots,dtype='<u4')
    palette[:len(popular)] = popular
    ranks = np.argsort(palette,kind='stable').astype(np.uint16)
    ordered = palette[ranks]

    def find(rgb):
        at = np.minimum(np.searchsorted(ordered,rgb),slots-1)
        return np.where(ordered[at]==rgb,ranks[at],slots)

    return palette,find


def encode(source, target, quality=6, partner=None, book=None, shared=None):
    sources,targets = (source,),(target,)
    if partner:
        sources += (partner[0],)
        targets += (partner[1],)
    banks = [Original(folder) for folder in sources]
    blocks = banks[0].blocks
    version,direct = (3,222) if partner else (2,246)
    if book:
        predict = neighbors.encoder(*book)
        version = 6 if partner and source.name=='Pickup' else 4
    else:
        slots = direct+(254-direct)*256
        palette,lookup = palette_for(banks,slots)
    # Sequential motion prefetches the next page. Keep smaller pages for
    # pickups, which can jump to any pose on a pointer event.
    limit = 2*PAGE if book and source.name!='Pickup' else PAGE

    def indexed(planes,w,h):
        # Pair adjacent rows in column order to keep repeated 2x2 details
        # together. An odd-height tile stays in its original row order.
        if h%2==0:
            planes = [p.reshape(h//2,2,w).transpose(0,2,1).ravel() for p in planes]
        rgb = color(planes[0])
        solid = (planes[0]>>24)==255
        # 0 is the exact transparent bin centre. Other invisible colours
        # must survive too, so preserve them with the other exceptions.
        clear = planes[0]==0x00040404
        if partner:
            rgb |= color(planes[1])<<15
            solid &= (planes[1]>>24)==255
            clear &= planes[1]==0x00040404
        ranks = lookup(rgb)
        rare = (~solid | (ranks>=slots)) & ~clear
        extended = (ranks>=direct) & (ranks<slots) & solid
        codes = (ranks+1).astype('u1')
        codes[clear] = 0
        codes[rare] = 255
        # Each lane has its own alpha and RGB15 exceptions. The codes and
        # the low byte of each extended index are shared by both outfits.
        extra = ranks[extended]-direct
        codes[extended] = direct+1+(extra>>8).astype('u1')
        parts = [bytes([version]),int(rare.sum()).to_bytes(4,'little'),codes.tobytes()]
        for pixels in planes:
            values = pixels[rare]
            parts.extend(((values>>24).astype('u1').tobytes(),color(values).astype('<u2').tobytes()))
        return b''.join(parts)+extra.astype('u1').tobytes()

    entries = [None]*len(blocks)
    pages = []
    page = bytearray()
    other,tiles = shared_tiles(shared,version) if shared else ([],{})
    matches = {}
    borrowed = {}
    budget = 0
    target.mkdir(parents=True,exist_ok=True)
    with (target/'poses.bin').open('wb') as f:
        def flush(final=False):
            if not page:
                return
            # Either reuse a complete page of sprites or leave the original
            # page intact. Keep at least one local page and bound cold reads.
            if matches and (pages or not final) and all(
                    hit and other[hit[0]][2]<=len(page)+SHARED_READ_SLACK for hit in matches.values()):
                borrowed.update(matches)
            else:
                payload = brotli.compress(bytes(page), quality=quality)
                pages.append([f.tell(),len(payload),len(page)])
                f.write(payload)
            matches.clear()
            page.clear()

        for i in order(source,len(blocks)):
            planes = [bank.read(i) for bank in banks]
            _,_,w,h = blocks[i]
            # ink.render centres each five-bit colour bin. Preserve arbitrary
            # RGBA composites verbatim, once if both outfits use the same art.
            if book:
                tile = predict(planes,w,h)
                if version==6:
                    tile = short_codes(tile,w*h)
            elif all(np.all((pixels & 0x070707)==0x040404) for pixels in planes):
                tile = indexed(planes,w,h)
            elif partner and not np.array_equal(*planes):
                tile = b'\4'+planes[0].tobytes()+planes[1].tobytes()
            else:
                tile = b'\0'+planes[0].tobytes()
            # A paired page expands more bytes per pose. Charge it a higher
            # pixel budget to bound the latency of a cold, random pickup.
            cost = max(len(tile),(3 if partner else 2)*w*h+1)
            if len(tile)>limit:
                raise ValueError(f'Tile exceeds the page limit: {source} {i}')
            if budget+cost > limit:
                flush()
                budget = 0
            entries[i] = [len(pages),len(page),w,h]
            if tiles:
                matches[i] = tiles.get((w,h,tile))
            page.extend(tile)
            budget += cost
        flush(final=True)
    if borrowed:
        # v5 prepends the source page descriptors. Every sprite still
        # resolves to exactly one page, with no chained bank or frame reads.
        used = sorted({hit[0] for hit in borrowed.values()})
        ranks = {pg:j for j,pg in enumerate(used)}
        pages = [other[pg] for pg in used]+pages
        for i,entry in enumerate(entries):
            if i in borrowed:
                pg,start,w,h = borrowed[i]
                entries[i] = [ranks[pg],start,w,h]
            else:
                entry[0] += len(used)
    for lane,folder in enumerate(targets):
        folder.mkdir(parents=True,exist_ok=True)
        if lane:
            # Keep the derived path in the build tree when changing modes.
            # The signed application can omit this empty placeholder.
            (folder/'poses.bin').write_bytes(b'')
        colors = [] if book else ((palette>>(lane*15)) & 32767).tolist()
        sheet = dict(version=version,palette=colors,pages=pages)
        if partner:
            sheet['lane'] = lane
        if borrowed:
            sheet.update(version=6 if version==6 else 5,shared=len(used))
        dump(folder/'index.json',entries)
        dump(folder/'pages.json',sheet)


def fingerprint(group,quality):
    # A changed costume invalidates both lanes of a shared page.
    digest = hashlib.sha256(Path(__file__).read_bytes())
    if quality==10:
        digest.update(Path(neighbors.__file__).read_bytes())
    digest.update(bytes([quality,len(group)]))
    for source,_ in group:
        for name in ('poses.bin','index.json','tracks.json','order.json'):
            if (source/name).is_file():
                with (source/name).open('rb') as stream:
                    digest.update(hashlib.file_digest(stream,'sha256').digest())
    return digest.digest()


def color_books(source,target,groups,hashes):
    # Only character banks with matching layouts share a table. A missing
    # companion or mismatched rig keeps the two independent v2 banks.
    outfits = {folder for pair in partners(source) for folder in pair}
    by_role = {}
    for folder,group in groups.items():
        parts = folder.relative_to(source).parts
        if len(parts)==2 and parts[0]=='Friends':
            by_role[parts] = [folder]
            continue
        if len(parts)<2 or parts[0] not in ('Characters','Toys','Moments','Visits','Lantern','Show','Events','Hatch'):
            continue
        if len(group)==1 and folder in outfits:
            continue
        role = parts[1]
        if (source/'Characters'/role/'character.json').is_file():
            by_role.setdefault(('Characters',role),[]).append(folder)

    def samples(folders):
        for folder in folders:
            banks = [Original(src) for src,_ in groups[folder]]
            count = len(banks[0].blocks)
            limit = 144 if folder.parent.name=='Friends' else 48
            for i in np.linspace(0,count-1,min(limit,count),dtype=int):
                _,_,w,h = banks[0].blocks[i]
                yield neighbors.join([bank.read(i) for bank in banks],w,h)

    books = {}
    for (section,role),folders in by_role.items():
        lanes = max(len(groups[f]) for f in folders)
        folders = [f for f in folders if len(groups[f])==lanes]
        path = target/section/role/'neighbors.bin'
        stamp = path.with_name('.packed')
        digest = hashlib.sha256(Path(neighbors.__file__).read_bytes())
        for folder in folders:
            digest.update(hashes[folder])
        signature = digest.hexdigest()
        old = path.read_bytes() if path.is_file() else b''
        checksum = hashlib.sha256(old).digest()
        if not old or not stamp.is_file() or stamp.read_text()!=signature+checksum.hex():
            raw = neighbors.train(lambda: samples(folders),lanes)
            checksum = hashlib.sha256(raw).digest()
            if raw!=old:
                path.write_bytes(raw)
            stamp.write_text(signature+checksum.hex())
        # A change outside the samples does not invalidate other banks.
        for folder in folders:
            books[folder] = path,checksum
    return books


def pack(job):
    group,quality,key,book,shared = job
    digest = hashlib.sha256(key)
    if book:
        digest.update(book[1])
    if shared:
        # A rebuilt source may change the compressed offsets as well as pixels.
        digest.update((shared/'.packed').read_bytes())
        digest.update((shared/'pages.json').read_bytes())
    def current(target,lane):
        stamp = target/'.packed'
        return (stamp.is_file() and stamp.read_text()==digest.hexdigest() and
                all((target/n).is_file() for n in ('poses.bin','index.json','pages.json')) and
                ((target/'poses.bin').stat().st_size==0)==(lane==1))
    if all(current(target,i) for i,(_,target) in enumerate(group)):
        return
    # Invalidate old stamps first so an interrupted change of mode cannot
    # cause a partial output to be accepted on the next build.
    for _,target in group:
        (target/'.packed').write_text('')
    encode(*group[0],quality,group[1] if len(group)==2 else None,book,shared)
    for _,target in group:
        (target/'.packed').write_text(digest.hexdigest())
        print('Packed',target,flush=True)


def compact(source,target,release=False):
    if source.resolve()==target.resolve():
        raise ValueError('Choose a separate destination')
    shutil.copytree(source,target,dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('poses.bin','index.json','pictures.bin','pictures.json',
                                                  '.packed','.DS_Store'))
    quality = 10 if release else 6
    groups = {p.parent:[(p.parent,target/p.parent.relative_to(source))]
              for p in sorted(source.rglob('poses.bin'))}
    if release:
        for classic,night in partners(source):
            if classic in groups and night in groups and compatible(classic,night):
                groups[classic].extend(groups.pop(night))
    hashes = {folder:fingerprint(group,quality) for folder,group in groups.items()}
    books = color_books(source,target,groups,hashes) if release else {}
    shared = {f:groups[other][0][1] for f,other in shared_sources(source)
              if f in books and books[f]==books.get(other)
              and len(groups[f])==len(groups[other])==2}
    jobs = [(group,quality,hashes[f],books.get(f),shared.get(f)) for f,group in groups.items()]
    with ProcessPoolExecutor(max_workers=min(3 if release else 6,os.cpu_count() or 2)) as pool:
        # Read only finished sources, also on incremental builds.
        list(pool.map(pack,(job for job in jobs if not job[-1])))
        list(pool.map(pack,(job for job in jobs if job[-1])))


if __name__ == '__main__':
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,nargs='?',default=base/'Generated')
    parser.add_argument('target',type=Path,nargs='?',default=base.parent/'Resources')
    parser.add_argument('--release',action='store_true',help='Share compatible costume pages and use Brotli quality 10')
    args = parser.parse_args()
    compact(args.source.resolve(),args.target.resolve(),args.release)
