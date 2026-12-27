"""Read released LFT1 pickup timelines without using the packer or the Swift player."""
import json
import struct
import unicodedata
import zlib


def read_lift(folder,tiles):
    path=folder/'tracks.bin'
    if not path.exists():
        return json.loads((folder/'tracks.json').read_bytes())
    if (folder/'tracks.json').exists():
        raise ValueError(f'Ambiguous pickup timeline: {folder}')
    data=path.read_bytes()
    parent=(folder.parent/'tracks.json').read_bytes()
    pages=(folder/'pages.json').read_bytes()
    if len(data)<28:
        raise ValueError(f'Truncated pickup header: {folder}')
    magic,check,count,rows,parts,names,size=struct.unpack_from('<4s6I',data)
    start=28+size
    ends=start+72*rows
    layers=ends+2*(8*rows+1)
    if (magic!=b'LFT1' or not count or rows not in (count,2*count)
            or not 1<=parts<=65535 or not 1<=names<=256 or len(data)!=layers+9*parts
            or zlib.crc32(data[8:],zlib.crc32(pages,zlib.crc32(parent)))!=check):
        raise ValueError(f'Invalid pickup header or checksum: {folder}')
    tracks=json.loads(parent)
    if any(len(tracks[k])!=count for k in ('ordinary','encore')):
        raise ValueError(f'Wrong parent timeline length: {folder}')
    labels=[]
    cursor=28
    while cursor<start:
        length=data[cursor]
        cursor+=1
        if not length or cursor+length>start:
            raise ValueError(f'Invalid pickup label length: {folder}')
        labels.append(data[cursor:cursor+length].decode('utf-8'))
        cursor+=length
    if len(labels)!=names or len({unicodedata.normalize('NFC',s) for s in labels})!=names:
        raise ValueError(f'Invalid pickup dictionary: {folder}')

    # Transpose the signed columns once. A row contains both initial
    # palms followed by the eight pairs of moving palm anchors.
    columns=struct.iter_unpack(f'<{rows}h',data[start:ends])
    hands=list(zip(*columns))
    cuts=struct.unpack_from(f'<{8*rows+1}H',data,ends)
    if cuts[0] or cuts[-1]!=parts or any(a>=b for a,b in zip(cuts,cuts[1:])):
        raise ValueError(f'Invalid pickup part ranges: {folder}')
    ids=struct.unpack_from(f'<{parts}H',data,layers)
    xyz=struct.iter_unpack(f'<{parts}h',data[layers+2*parts:layers+8*parts])
    keys=data[layers+8*parts:]
    if max(ids)>=tiles or max(keys)>=names:
        raise ValueError(f'Invalid pickup tile or label index: {folder}')
    pieces=[dict(id=i,x=x,y=y,z=z,name=labels[k]) for i,x,y,z,k in zip(ids,*xyz,keys)]
    result=[]
    for row,coords in enumerate(hands):
        steps=[]
        for beat in range(8):
            key=8*row+beat
            offset=4*(beat+1)
            steps.append(dict(hands=list(coords[offset:offset+4]),parts=pieces[cuts[key]:cuts[key+1]]))
        result.append(dict(start=list(coords[:4]),steps=steps))
    return dict(ordinary=result[:count],encore=result[-count:])


def compare_lifts(original,release,index):
    folders={p.parent.relative_to(original) for p in original.glob('**/Pickup/tracks.json')}
    packed={p.parent.relative_to(release) for p in release.glob('**/Pickup/tracks.bin')}
    legacy={p.parent.relative_to(release) for p in release.glob('**/Pickup/tracks.json')}
    if packed & legacy or packed | legacy != folders:
        raise ValueError('Missing, extra or ambiguous pickup timeline')
    samples=parts=0
    for name in sorted(folders):
        source=original/name
        target=release/name
        raw=(source/'tracks.json').read_bytes()
        if name in legacy:
            if (target/'tracks.json').read_bytes()!=raw:
                raise ValueError(f'Different legacy pickup timeline: {name}')
            continue
        if (source.parent/'tracks.json').read_bytes()!=(target.parent/'tracks.json').read_bytes():
            raise ValueError(f'Different parent timeline: {name}')
        wanted=json.loads(raw)
        got=read_lift(target,len(index(target)))
        if wanted.keys()!=got.keys():
            raise ValueError(f'Different pickup variants: {name}')
        for mode,rows in got.items():
            if len(rows)!=len(wanted[mode]):
                raise ValueError(f'Different pickup count: {name} {mode}')
            for i,(a,b) in enumerate(zip(wanted[mode],rows)):
                # Include types, order, labels and every component of each
                # anchor and layer. Do not accept rounded fractional values.
                if json.dumps(a,sort_keys=True)!=json.dumps(b,sort_keys=True):
                    raise ValueError(f'Different pickup row: {name} {mode} #{i}')
                samples+=1
                parts+=sum(len(step['parts']) for step in b['steps'])
    if folders:
        print('PASS pickup timelines',len(packed),'LFT1,',len(legacy),'legacy JSON,',
              samples,'restored samples,',samples*9,'palm pairs,',parts,'ordered layers')
    return len(folders)
