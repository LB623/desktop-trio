"""Pack original drawing commands, with lossless corrections against the raster master."""
import argparse
import ctypes
from pathlib import Path
import json
import os
import shutil
import struct
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from segments import build_helper,write_pages
from lifttracks import write_track
from compact import partners,compatible


def pack_masks(data):
    """Index identical 256-bit silhouette rows without a decompression cache."""
    if not data or len(data)%(256*204//8):
        raise ValueError('Invalid 256x204 hit masks')
    rows,ids=np.unique(np.frombuffer(data,'V32'),return_inverse=True)
    if len(rows)>65536:
        return data
    payload=ids.astype('<u2').tobytes()+rows.tobytes()
    if len(payload)+16>=len(data):
        return data
    return struct.pack('<4sIII',b'HIT1',len(data),len(rows),zlib.crc32(payload))+payload


def write_masks(source,target):
    # A costume may share the mask only if every source bit agrees.
    # The marker has no filename. It can only point to its own classic cut.
    for f in sorted(source.rglob('hit.bin')):
        path=f.relative_to(source)
        data=f.read_bytes()
        payload=None
        if path.parts[-3:]==('Skins','night','hit.bin'):
            base=path.parents[1]/'classic'/'hit.bin'
            if (target/base).is_file() and (source/base).read_bytes()==data:
                blob=(target/base).read_bytes()
                payload=struct.pack('<4sIII',b'HITR',len(data),len(blob),zlib.crc32(blob))
        (target/path).write_bytes(payload or pack_masks(data))


class Painter:
    def __init__(self,library):
        raster=ctypes.CDLL(str(library)).TrioRaster
        raster.argtypes=[ctypes.c_char_p,ctypes.c_size_t]+[ctypes.c_int]*6+[ctypes.c_bool,ctypes.c_void_p]
        raster.restype=ctypes.c_bool
        self.raster=raster

    def encode(self,folder,records,files,index,i,guest,lane):
        skps,poses=files
        offset,length,w,h=index[i]
        poses.seek(offset)
        original=zlib.decompress(poses.read(length),-15)
        if len(original)!=4*w*h:
            raise ValueError((folder,i,'wrong pixel count'))
        spec=records[i]
        repairs=0
        if spec:
            start,size,width,height,x,y,*special=spec
            skps.seek(start)
            picture=skps.read(size)
            if len(picture)!=size or special not in ([],[1]):
                raise ValueError((folder,i,'invalid picture'))
            pixels=np.empty(w*h,dtype='<u4')
            if not self.raster(picture,size,width,height,x,y,w,h,guest,pixels.ctypes.data):
                raise ValueError((folder,i,'replay failed'))
            if special:
                pixels[pixels<0x01000000]=0
            target=np.frombuffer(original,dtype='<u4')
            changed=np.flatnonzero(pixels!=target)
            repairs=len(changed)
            tail=b''
            if repairs:
                tail=np.column_stack((changed,target[changed])).astype('<u4').tobytes()
            flags=size|(int(guest)<<31)|(bool(special)<<30)
            body=struct.pack('<IHHHH',flags,width,height,x,y)+picture+tail
        if not spec or len(body)>=len(original)+12:
            body=bytes(12)+original
            repairs=-1
        seed=(((i|(lane<<31))*2654435761)^(w<<16)^h)&0xffffffff
        return struct.pack('<II',8+len(body),zlib.crc32(body,seed))+body,repairs


def pack(job):
    from contextlib import ExitStack
    folders,targets,library,helper=job
    painter=Painter(library)
    first=folders[0]
    guest=first.parent.name=='Friends'
    inputs=[]
    with ExitStack() as stack:
        for folder in folders:
            def load(key):
                return json.loads((folder/(key+'.json')).read_bytes())
            rows,blocks=load('pictures'),load('index')
            if len(rows)!=len(blocks) or not rows:
                raise ValueError(f'Missing pictures in {folder}')
            streams=[stack.enter_context((folder/name).open('rb')) for name in ('pictures.bin','poses.bin')]
            inputs.append((folder,rows,streams,blocks))
        count=len(inputs[0][-1])
        if len(inputs)==2 and [b[2:] for b in inputs[0][-1]]!=[b[2:] for b in inputs[1][-1]]:
            raise ValueError(f'Paired layouts differ in {first}')
        repaired=literal=0

        def records():
            nonlocal repaired,literal
            for i in range(count):
                for lane,source in enumerate(inputs):
                    record,patches=painter.encode(*source,i,guest,lane)
                    if patches<0:
                        literal+=1
                    else:
                        repaired+=patches
                    yield lane,record,*source[-1][i][2:]
        size=write_pages(targets,records(),helper)
        print(first, count*len(inputs),size,repaired,literal,flush=True)


def jobs(source,target,library,helper):
    folders={f.parent for f in source.rglob('poses.bin')}
    if not folders:
        raise ValueError('Empty artwork tree')
    pairs={a:b for a,b in partners(source) if a in folders and b in folders and compatible(a,b)}
    for first in sorted(folders-set(pairs.values())):
        group=[first,pairs[first]] if first in pairs else [first]
        yield group,[target/f.relative_to(source) for f in group],library,helper


def encode(source,target,library):
    if target==source or source in target.parents or target in source.parents:
        raise ValueError('Choose a separate output folder')
    if target.exists() and any(target.iterdir()):
        raise ValueError(f'Use an empty output folder to avoid stale banks: {target}')
    if not library.is_file():
        raise ValueError('Build Mac/Ink first')
    skip=shutil.ignore_patterns('poses.bin','index.json','pictures.bin','pictures.json','hit.bin',
                                '.packed','.DS_Store')
    def omit(path,names):
        excluded=skip(path,names)
        if Path(path).name=='Pickup':
            excluded.add('tracks.json')
        return excluded
    shutil.copytree(source,target,dirs_exist_ok=True,ignore=omit)
    write_masks(source,target)
    helper=build_helper(library.parent)
    with ProcessPoolExecutor(max_workers=min(6,os.cpu_count() or 1)) as pool:
        list(pool.map(pack,jobs(source,target,library,helper)))
    for track in sorted(source.glob('**/Pickup/tracks.json')):
        write_track(track,target/track.parent.relative_to(source))


if __name__=='__main__':
    base=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,nargs='?',default=base/'Generated')
    parser.add_argument('target',type=Path,nargs='?',default=base.parent/'Resources')
    args=parser.parse_args()
    encode(args.source.resolve(),args.target.resolve(),base.parent/'.build/Ink/libTrioInk.dylib')
