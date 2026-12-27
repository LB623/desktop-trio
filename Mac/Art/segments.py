"""Make seekable v8 pages. Only the encoder needs the local C++ helper."""
import ctypes
import subprocess
from pathlib import Path

import brotli

from archive import dump
from indexpack import encode_index

PAGE=768*1024
MAX_TILE=2097152


def build_helper(folder):
    folder.mkdir(parents=True,exist_ok=True)
    output=folder/'segments.dylib'
    subprocess.run(['xcrun','clang++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-dynamiclib',
                    str(Path(__file__).with_suffix('.cpp')),'-o',str(output)],check=True)
    return output


class Page:
    def __init__(self,path):
        lib=self.lib=ctypes.CDLL(str(path))
        lib.TrioIndexCreate.argtypes=[]
        lib.TrioIndexCreate.restype=ctypes.c_void_p
        for name in ('TrioIndexClear','TrioIndexFree'):
            fn=getattr(lib,name)
            fn.argtypes=[ctypes.c_void_p]
            fn.restype=None
        lib.TrioAppend.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint32,
                                ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32]
        lib.TrioAppend.restype=ctypes.c_uint32
        self.buffer=ctypes.create_string_buffer(PAGE+MAX_TILE)
        self.size=0

    def __enter__(self):
        self.index=self.lib.TrioIndexCreate()
        if not self.index:
            raise MemoryError('Unable to index page fragments')
        return self

    def __exit__(self,*unused):
        self.lib.TrioIndexFree(self.index)

    def append(self,record):
        if not 20<=len(record)<=MAX_TILE:
            raise ValueError('Invalid tile size')
        length=self.lib.TrioAppend(self.index,record,len(record),self.buffer,self.size,len(self.buffer))
        if not length or length>len(record):
            raise ValueError('Invalid segment recipe')
        return length

    def flush(self,output,pages):
        if not self.size:
            return
        payload=brotli.compress(self.buffer[:self.size],quality=11)
        pages.append([output.tell(),len(payload),self.size])
        output.write(payload)
        self.lib.TrioIndexClear(self.index)
        self.size=0


def write_pages(targets,records,helper):
    pages=[]
    positions=[[] for _ in targets]
    for target in targets:
        target.mkdir(parents=True,exist_ok=True)
    with (targets[0]/'poses.bin').open('xb') as output,Page(helper) as page:
        for lane,record,width,height in records:
            # A large literal is still legal on a page of its own.
            if page.size>=PAGE:
                page.flush(output,pages)
            size=page.append(record)
            if page.size and page.size+size>PAGE:
                # Discard the trial bytes after the end of this page.
                # A retry starts with an empty index, never a back-reference.
                page.flush(output,pages)
                size=page.append(record)
            positions[lane].append([len(pages),page.size,width,height])
            page.size+=size
        page.flush(output,pages)
        total=output.tell()
    if not pages or len({len(idx) for idx in positions})!=1:
        raise ValueError('Unpaired or empty banks')
    for lane,target in enumerate(targets):
        info=dict(version=8,pages=pages,palette=[])
        if len(targets)==2:
            info['lane']=lane
        if lane:
            (target/'poses.bin').touch(exist_ok=False)
        dump(target/'pages.json',info)
        encode_index(target,positions[lane])
    return total
