"""Independent reader for the build-time RGBA and compact release formats."""
import ctypes
import json
import os
import struct
import sys
import zlib
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import numpy as np
from liftcheck import compare_lifts


def classic(folder):
    """Resolve only the fixed costume layout. Headers carry no path data."""
    folder=folder.absolute()
    roles={'night':'dali','star':'xiaoman','indigo':'aliu','ember':'laojiao'}
    if folder.parts[-4:] in [('Characters',name,'Skins','night') for name in roles.values()]:
        return folder.with_name('classic')
    if folder.name in ('night','indigo','ember') and folder.parent.name in ('Events','Hatch','Show'):
        return folder.with_name(roles[folder.name])
    base=folder.parent if folder.name=='Pickup' else folder
    if base.parent.name=='Toys':
        role=base
    elif base.parent.parent.name=='Moments' and base.name in ('type','cinema','heat','cell','coffee'):
        role=base.parent
    elif base.parent.parent.name=='Lantern' and base.parent.name in ('night','star') and base.name in ('catch' if base.parent.name=='night' else 'send','reply'):
        role=base.parent
    elif base.parent.parent.name=='Visits' and base.name in ('send','catch','reply') and base.parent.name in ('night','indigo','ember'):
        role=base.parent
    else:
        raise ValueError(f'Unexpected paired bank: {folder}')
    owner=roles[role.name]
    return role.with_name(owner)/folder.relative_to(role)


def shared_bank(source):
    base=source.parent if source.name=='Pickup' else source
    section,role,action=base.parts[-3:]
    if section=='Visits' and role in ('dali','aliu','laojiao') and action=='send':
        bank=base.parents[2]/'Toys'/role
    elif section in ('Visits','Lantern') and role=='dali' and action=='reply':
        bank=base.with_name('catch')
    else:
        raise ValueError(f'Unexpected shared bank: {source}')
    return bank/source.relative_to(base)


def table_path(folder):
    if folder.parent.name=='Friends':
        return (folder/'neighbors.bin').absolute()
    base=folder.parent if folder.name=='Pickup' else folder
    if base.parent.name=='Skins' and base.parents[2].name=='Characters':
        role=base.parent.parent
    elif base.parent.name in ('Toys','Show','Hatch','Events'):
        role=base
    elif base.parent.parent.name in ('Moments','Visits','Lantern'):
        role=base.parent
    else:
        raise ValueError(f'Unexpected character bank: {folder}')
    return (role.parent.parent/'Characters'/role.name/'neighbors.bin').absolute()


def table(path):
    # The same output path can contain a new book after an incremental build.
    data=path.read_bytes()
    magic,lanes,count,rows=struct.unpack_from('<4sIII',data)
    assert magic==b'NBR4' and lanes in (1,2) and 0<count<=24352 and rows==min(count,8192)
    colors=np.frombuffer(data,'<u4',lanes*count,16).reshape(count,lanes)
    matrix=np.frombuffer(data,'<u2',offset=16+4*lanes*count).reshape(rows,128)
    return colors,matrix


def predicted(raw,start,w,h,colors,matrix,lane,version):
    tag,extra,rare=struct.unpack_from('<BII',raw,start)
    n=w*h
    if version==6:
        assert tag==6
        count,=struct.unpack_from('<I',raw,start+9)
        packed=np.frombuffer(raw,np.uint8,(n+3)//4,start+13)
        codes=((packed[:,None]>>np.arange(0,8,2,dtype=np.uint8))&3).ravel()
        assert not codes[n:].any()
        keys=codes[:n]
        escapes=keys==3
        assert count==escapes.sum()
        offset=start+13+len(packed)
        full=np.frombuffer(raw,np.uint8,count,offset)
        assert np.all(full>=3)
        keys[escapes]=full
        offset+=count
    else:
        assert tag==5
        keys=np.frombuffer(raw,np.uint8,n,start+9)
        offset=start+9+n
    direct=(keys>=128)&(keys<160)
    extended=(keys>=160)&(keys<255)
    literal=keys==255
    assert extra==extended.sum() and rare==literal.sum()
    ranks=np.full(n,65535,dtype='<u2')
    ranks[direct]=keys[direct]-128
    low=np.frombuffer(raw,np.uint8,extra,offset)
    ranks[extended]=32+(keys[extended].astype('<u2')-160)*256+low

    # Resolve the horizontal chains together, then every lower pixel in
    # parallel. The trailing odd row has no lower neighbours in the stream.
    paired=(h-h%2)*w
    upper=np.arange(0,paired,2).reshape(h//2,w)
    if h%2:
        upper=np.vstack((upper,np.arange(paired,n)))
    prev=np.zeros(len(upper),dtype='<u2')
    for column in upper.T:
        relative=keys[column]<128
        use=column[relative]
        ranks[use]=matrix[prev[relative],keys[use]]
        prev=ranks[column]
    lower=np.arange(1,paired,2)
    use=lower[keys[lower]<128]
    ranks[use]=matrix[ranks[use-1],keys[use]]
    assert np.all(ranks[~literal]<len(colors))
    lanes=colors.shape[1]
    values=np.empty(n,dtype='<u4')
    values[~literal]=colors[ranks[~literal],lane]
    values[literal]=np.frombuffer(raw,'<u4',rare*lanes,offset+extra).reshape(rare,lanes)[:,lane]
    out=np.empty((h,w),dtype='<u4')
    out[::2]=values[upper]
    out[1::2]=values[lower].reshape(h//2,w)
    return out.view('u1').reshape(h,w,4)


@lru_cache(1)
def replay():
    # Never load executable code from the supplied bank or its metadata.
    root=Path(__file__).resolve().parents[1]
    selected=os.environ.get('TRIO_INK_LIBRARY')
    paths=[Path(selected)] if selected else [root/'底下那仨.app/Contents/Frameworks/libTrioInk.dylib',
                                             root/'.build/Ink/libTrioInk.dylib']
    for path in paths:
        if path.is_file():
            fn=ctypes.CDLL(str(path)).TrioReplay
            fn.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_uint32,
                         ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
            fn.restype=ctypes.c_bool
            return fn
    raise FileNotFoundError('Build libTrioInk.dylib before checking drawing banks')


def segment_index(raw):
    """Map valid page boundaries without expanding any earlier recipes."""
    records,anchors={},[]
    pos=0
    while pos+4<=len(raw):
        tag,=struct.unpack_from('<I',raw,pos)
        size=tag&0x7fffffff
        minimum=20 if tag==size else 16
        if not minimum<=size<=len(raw)-pos:
            break
        records[pos]=size
        if tag==size:
            anchors.append(pos)
        pos+=size
    return records,anchors


def segment(raw,start,layout):
    records,anchors=layout
    if start not in records:
        raise ValueError('Not a v8 record boundary')
    size=records[start]
    end=start+size
    if not raw[start+3]&128:
        return raw[start:end]
    length,=struct.unpack_from('<I',raw,start+4)
    if not size+16<length<=2_097_152:
        raise ValueError('Invalid v8 output length')
    out=bytearray()
    pos=start+8
    while pos<end:
        if end-pos<8:
            raise ValueError('Truncated v8 command')
        literal,copy,source=struct.unpack_from('<HHI',raw,pos)
        pos+=8
        if literal>end-pos or literal+copy>length-len(out):
            raise ValueError('Invalid v8 command size')
        out.extend(raw[pos:pos+literal])
        pos+=literal
        if not copy:
            if source or not literal or pos!=end:
                raise ValueError('Invalid v8 literal tail')
            break
        # The span must be wholly inside one earlier verbatim record.
        k=bisect_right(anchors,source)-1
        if k<0 or copy<16 or anchors[k]>=start or source+copy>anchors[k]+records[anchors[k]]:
            raise ValueError('Invalid v8 copy span')
        out.extend(raw[source:source+copy])
    if len(out)!=length or int.from_bytes(out[:4],'little')!=length:
        raise ValueError('Truncated or mismatched v8 record')
    return bytes(out)


def checked_record(raw,start,w,h,i,lane):
    # Cross-check framing and lane selection independently of native replay.
    length,check=struct.unpack_from('<II',raw,start)
    if not 20<=length<=len(raw)-start:
        raise ValueError(f'Invalid v7 record length at {i}')
    record=raw[start:start+length]
    ident=i|(lane<<31)
    seed=((ident*2654435761)^(w<<16)^h)&0xffffffff
    if zlib.crc32(record[8:],seed)!=check:
        raise ValueError(f'Invalid v7 record checksum at {i}')
    return record


def picture(record,w,h,i,lane):
    pixels=np.empty((h,w,4),dtype=np.uint8)
    if not replay()(record,len(record),i|(lane<<31),w,h,pixels.ctypes.data):
        raise ValueError(f'Unplayable v7 record at {i}')
    return pixels


def read_index(folder):
    file=folder/'index.bin'
    if not file.exists():
        return json.loads((folder/'index.json').read_bytes())
    meta=(folder/'pages.json').read_bytes()
    sheet=json.loads(meta)
    raw=file.read_bytes()
    if len(raw)<16:
        raise ValueError(f'Short drawing index: {folder}')
    magic,n,pages_crc,data_crc=struct.unpack_from('<4sIII',raw)
    pages=sheet['pages']
    if (magic!=b'IDX1' or not n or len(raw)!=16+6*n or sheet['version'] not in (7,8)
            or not 1<=len(pages)<=256 or zlib.crc32(meta)!=pages_crc or zlib.crc32(raw[16:])!=data_crc):
        raise ValueError(f'Invalid drawing index: {folder}')
    minimum=16 if sheet['version']==8 else 20
    previous=0
    rows=[]
    for i in range(n):
        value=int.from_bytes(raw[16+i::n],'little')
        address=value>>19
        page,offset=divmod(address,1<<21)
        w,h=(value>>9)&1023,value&511
        if (address<previous or page>=len(pages) or offset+minimum>pages[page][2]
                or not 1<=w<=640 or not 1<=h<=420):
            raise ValueError(f'Invalid drawing index row: {folder} #{i}')
        rows.append([page,offset,w,h])
        previous=address+minimum
    return rows


def reader(folder,*,records=False):
    index=read_index(folder)
    header=folder/'pages.json'
    if not header.exists():
        if records:
            raise ValueError(f'Not a drawing bank: {folder}')
        buf=(folder/'poses.bin').read_bytes()
        def legacy(i):
            a,n,w,h=index[i]
            data=np.frombuffer(zlib.decompress(buf[a:a+n],-15),np.uint8).reshape(h,w,4)
            if not (folder/'order.json').exists():
                mask=np.packbits(data[:,:,3]>=16,bitorder='little').tobytes()
                assert buf[a+n:a+n+len(mask)]==mask
            return data
        return legacy

    import brotli
    sheet=json.loads(header.read_bytes())
    version=sheet['version']
    if records and version not in (7,8):
        raise ValueError(f'Not a drawing bank: {folder}')
    assert (version,len(sheet['palette'])) in ((1,255),(2,2294),(3,8414),(4,0),(5,0),(6,0),(7,0),(8,0))
    if version==6:
        assert folder.name=='Pickup' and 'lane' in sheet
    assert all(0<=value<32768 for value in sheet['palette'])
    palette=np.array(sheet['palette']+[0],dtype='<u2')
    assert version!=3 or 'lane' in sheet
    assert version>=3 or 'lane' not in sheet
    lane=sheet.get('lane',0)
    assert lane in (0,1)
    source=classic(folder) if lane else folder
    buf=(source/'poses.bin').read_bytes()
    if version in (7,8):
        pages=sheet['pages']
        minimum=16 if version==8 else 20
        assert index and len(index)<2**31 and pages and type(lane) is int
        assert all(0<=a and 0<n<=len(buf)-a and 0<size<=2_097_152 for a,n,size in pages)
        assert all(0<=p<len(pages) and 0<=start<=pages[p][2]-minimum and
                   1<=w<=640 and 1<=h<=420 for p,start,w,h in index)
        if lane:
            assert dict(sheet,lane=0)==json.loads((source/'pages.json').read_bytes())
            paired=read_index(source)
            assert [b[2:] for b in paired]==[b[2:] for b in index]
    elif version>=4:
        colors,matrix=table(table_path(source))
        assert colors.shape[1]==(2 if 'lane' in sheet else 1)
    assert version==6 or ('shared' in sheet)==(version==5)
    shared=sheet.get('shared',0)
    if 'shared' in sheet:
        assert 'lane' in sheet and type(shared) is int and 0<shared<len(sheet['pages'])
        bank=shared_bank(source)
        header=json.loads((bank/'pages.json').read_bytes())
        assert header['version']==(6 if version==6 else 4) and header['lane']==0
        assert header['palette']==[] and 'shared' not in header
        # A borrowed prefix must be an ordered subset of real source pages.
        available=iter(header['pages'])
        assert all(p in available for p in sheet['pages'][:shared])
        other=(bank/'poses.bin').read_bytes()

    @lru_cache(8)
    def page(p):
        a,n,size=sheet['pages'][p]
        data=other if p<shared else buf
        raw=brotli.decompress(data[a:a+n])
        assert len(raw)==size
        return raw

    @lru_cache(8)
    def layout(p):
        return segment_index(page(p))

    def record(i):
        p,start,w,h=index[i]
        raw=page(p)
        if version==8:
            raw=segment(raw,start,layout(p))
            start=0
        return checked_record(raw,start,w,h,i,lane)

    if records:
        return record

    def indexed(raw,start,n):
        count=int.from_bytes(raw[start+1:start+5],'little')
        ids=np.frombuffer(raw,np.uint8,n,start+5)
        limit=222 if version==3 else 246
        direct=(ids>0)&(ids<=limit)
        extra=(ids>limit)&(ids<=254)
        rare=ids==255
        assert count==rare.sum()
        # Each lane carries its own exceptions. Extended indices follow
        # all lanes, independently of which costume is currently decoded.
        pos=start+5+n+3*count*lane
        tail=start+5+n+3*count*(2 if version==3 else 1)
        alpha=np.full(n,255,np.uint8)
        alpha[ids==0]=0
        alpha[rare]=np.frombuffer(raw,np.uint8,count,pos)
        codes=np.zeros(n,dtype='<u2')
        codes[rare]=np.frombuffer(raw,'<u2',count,pos+count)
        codes[direct]=palette[ids[direct]-1]
        low=np.frombuffer(raw,np.uint8,int(extra.sum()),tail)
        codes[extra]=palette[limit+(ids[extra].astype('<u2')-limit-1)*256+low]
        return codes,alpha

    def decode(i):
        p,start,w,h=index[i]
        if version in (7,8):
            return picture(record(i),w,h,i,lane)
        raw=page(p)
        n=w*h
        if version>=4:
            return predicted(raw,start,w,h,colors,matrix,lane,version)
        if raw[start]==0:
            return np.frombuffer(raw,np.uint8,4*n,start+1).reshape(h,w,4)
        if version==3 and raw[start]==4:
            assert start+1+8*n<=len(raw)
            return np.frombuffer(raw,np.uint8,4*n,start+1+4*n*lane).reshape(h,w,4)
        assert raw[start]==version
        if version==1:
            ids=np.frombuffer(raw,np.uint8,n,start+1)
            codes=palette[ids]
            rare=ids==255
            codes[rare]=np.frombuffer(raw,'<u2',int(rare.sum()),start+1+2*n)
            alpha=np.frombuffer(raw,np.uint8,n,start+1+n)
        else:
            codes,alpha=indexed(raw,start,n)
        rgba=np.empty((n,4),np.uint8)
        for channel in range(3):
            rgba[:,channel]=((codes>>(5*channel))&31)*8+4
        rgba[:,3]=alpha
        if version>=2 and h%2==0:
            return rgba.reshape(h//2,w,2,4).transpose(0,2,1,3).reshape(h,w,4)
        return rgba.reshape(h,w,4)
    return decode


def hit_map(blob,size):
    """Expand the release row table independently of the Swift hit tester."""
    assert size>0 and size%6528==0
    if len(blob)==size:
        return blob
    magic,length,n,crc=struct.unpack_from('<4sIII',blob)
    assert magic==b'HIT1' and length==size and 0<n<=65536
    offset=16+size//16
    assert len(blob)==offset+n*32<size and zlib.crc32(blob[16:])==crc
    ids=np.frombuffer(blob,'<u2',size//32,16)
    assert ids.max()<n
    return np.frombuffer(blob,'u1',offset=offset).reshape(n,32)[ids].tobytes()


def inventory(original,release):
    """Catch old banks left behind by an incremental copy before packaging."""
    def files(root):
        return {p.relative_to(root) for p in root.rglob('*')
                if p.is_file() and p.name not in ('.DS_Store','.packed')}
    source={p for p in files(original) if p.name not in ('pictures.json','pictures.bin')}
    actual=files(release)
    expected=set(source)
    for path in source:
        if path.parts[-2:]==('Pickup','tracks.json') and path.with_suffix('.bin') in actual:
            expected.remove(path)
            expected.add(path.with_suffix('.bin'))
        if path.name!='poses.bin':
            continue
        header=path.with_name('pages.json')
        expected.add(header)
        sheet=json.loads((release/header).read_bytes())
        if sheet['version'] in (7,8):
            if (release/path.with_name('index.bin')).is_file():
                expected.discard(path.with_name('index.json'))
                expected.add(path.with_name('index.bin'))
            if sheet.get('lane')==1:
                assert (release/path).stat().st_size==0
        elif sheet['version']>=4:
            folder=(release/path.parent).absolute()
            bank=classic(folder) if sheet.get('lane')==1 else folder
            expected.add(table_path(bank).relative_to(release.absolute()))
            if sheet['version']==6 and bank!=folder:
                assert (folder/'poses.bin').stat().st_size==0
                assert dict(sheet,lane=0)==json.loads((bank/'pages.json').read_bytes())
                assert (folder/'index.json').read_bytes()==(bank/'index.json').read_bytes()
    allowed={Path(name) for name in ('LICENSE','ARTWORK.md','AppIcon.icns','Studio.html','LICENSE_SKIA','Friends/shadow.bits','SceneSampling.bin')}
    missing=expected-actual
    extra=actual-expected-allowed
    if missing or extra:
        raise ValueError(f'Check stale or missing assets. Missing {sorted(missing)[:5]}, extra {sorted(extra)[:5]}')
    compare_lifts(original,release,read_index)
    base_bytes=0
    for path in sorted(source):
        if path.name=='hit.bin':
            master=(original/path).read_bytes()
            data=(release/path).read_bytes()
            if len(data)==16 and data.startswith(b'HITR'):
                assert path.parts[-3:]==('Skins','night','hit.bin')
                _,length,n,crc=struct.unpack('<4sIII',data)
                data=(release/path.parents[1]/'classic'/'hit.bin').read_bytes()
                assert length==len(master) and len(data)==n>16 and zlib.crc32(data)==crc
            assert hit_map(data,len(master))==master,path
            base_bytes+=len(master)
    print('PASS asset inventory',len(actual),'files,',base_bytes,'base mask bytes')


def compare_records(reference,release):
    """Compare every drawing byte, including commands that leave no visible mark."""
    def banks(root):
        return {p.parent.relative_to(root) for p in root.rglob('pages.json')
                if json.loads(p.read_bytes())['version'] in (7,8)}
    expected=banks(reference)
    assert expected and expected==banks(release),'Drawing bank list changed'
    count=total=converted=0
    for path in sorted(expected):
        a,b=reference/path,release/path
        converted+=json.loads((b/'pages.json').read_bytes())['version']==8
        before,after=reader(a,records=True),reader(b,records=True)
        ia,ib=read_index(a),read_index(b)
        assert len(ia)==len(ib),path
        for i,(old,new) in enumerate(zip(ia,ib)):
            original=before(i)
            if old[2:]!=new[2:] or original!=after(i):
                raise ValueError(f'Different drawing {path} #{i}')
            count+=1
            total+=len(original)
    print('PASS',len(expected),'drawing banks,',converted,'v8,',count,'records,',total,'restored bytes')


if __name__=='__main__':
    if sys.argv[1:2]==['--lifts']:
        original,release=map(Path,sys.argv[2:])
        if not compare_lifts(original,release,read_index):
            raise ValueError('No pickup timelines found')
        sys.exit(0)
    if sys.argv[1:2]==['--records']:
        compare_records(*map(Path,sys.argv[2:]))
        sys.exit(0)
    original,release=map(Path,sys.argv[1:])
    inventory(original,release)
    checked=0
    for file in sorted(original.rglob('poses.bin')):
        bank=file.parent.relative_to(original)
        count=len(read_index(file.parent))
        raw,packed=reader(file.parent),reader(release/bank)
        for i in sorted({0,count//2,count-1}):
            assert np.array_equal(raw(i),packed(i)),(bank,i)
            checked+=1
    assert checked
    print('PASS Python framing and RGBA samples (v7/v8 use native replay)',checked)
