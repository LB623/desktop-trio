"""Produce seekable eight-beat pickup tracks. Unknown authoring formats stay JSON."""
import json
import shutil
import struct
import unicodedata
import zlib


def checksum(folder,payload):
    # Bind to timeline and art layout without baking the character name
    # or a machine-specific path into a reusable package.
    seed=zlib.crc32((folder.parent/'tracks.json').read_bytes())
    seed=zlib.crc32((folder/'pages.json').read_bytes(),seed)
    return zlib.crc32(payload,seed)


def encode(book):
    if set(book)!={'ordinary','encore'}:
        return
    ordinary=book['ordinary']
    if not ordinary or len(ordinary)!=len(book['encore']):
        return
    # JSON keeps booleans and integer positions distinct even though
    # equality in Python treats a zero coordinate like False.
    same=ordinary==book['encore'] and json.dumps(ordinary)==json.dumps(book['encore'])
    rows=ordinary if same else ordinary+book['encore']
    names={}
    # Column-major values keep long runs of matching hand positions and
    # layer offsets adjacent on disk. Lookup never needs a previous beat.
    hands=[[] for _ in range(36)]
    ends=[0]
    parts=[[] for _ in range(5)]
    for track in rows:
        if set(track)!={'start','steps'} or len(track['steps'])!=8:
            return
        positions=[track['start']]
        for step in track['steps']:
            if set(step)!={'hands','parts'} or not step['parts']:
                return
            positions.append(step['hands'])
            for part in step['parts']:
                if set(part)!={'name','id','x','y','z'} or not isinstance(part['name'],str):
                    return
                name=part['name']
                if name not in names:
                    names[name]=len(names)
                for col,key in zip(parts,('id','x','y','z')):
                    col.append(part[key])
                parts[-1].append(names[name])
            ends.append(len(parts[0]))
        for j,coords in enumerate(positions):
            if len(coords)!=4:
                return
            for k,value in enumerate(coords):
                hands[j*4+k].append(value)
    if len(names)>256 or ends[-1]>65535:
        return
    # Swift String equality is canonically equivalent. Avoid collapsing
    # authors' byte-distinct layer names into one identifier on import.
    if len({unicodedata.normalize('NFC',name) for name in names})!=len(names):
        return
    text=bytearray()
    for name in names:
        raw=name.encode()
        if not 1<=len(raw)<=255:
            return
        text.append(len(raw))
        text.extend(raw)
    def column(code,values):
        if any(type(v)!=int for v in values):
            raise ValueError('Use JSON for non-integral components')
        return struct.pack('<'+str(len(values))+code,*values)
    try:
        sizes=struct.pack('<5I',len(ordinary),len(rows),ends[-1],len(names),len(text))
        return (sizes+text+b''.join(column('h',c) for c in hands)+column('H',ends)
                +b''.join(column(fmt,c) for fmt,c in zip('HhhhB',parts)))
    except (ValueError,struct.error):
        # Never quantize a coordinate or a fractional z-order.
        return None


def write_track(source,target):
    body=encode(json.loads(source.read_bytes()))
    if body is None:
        shutil.copyfile(source,target/'tracks.json')
        return
    with (target/'tracks.bin').open('xb') as output:
        output.write(struct.pack('<4sI',b'LFT1',checksum(target,body)))
        output.write(body)
