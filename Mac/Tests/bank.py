"""Independent reader for the build-time RGBA and compact release formats."""
import json
import zlib
from functools import lru_cache

import numpy as np


def reader(folder):
    index=json.loads((folder/'index.json').read_bytes())
    buf=(folder/'poses.bin').read_bytes()
    header=folder/'pages.json'
    if not header.exists():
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
    assert sheet['version']==1 and len(sheet['palette'])==255
    palette=np.array(sheet['palette']+[0],dtype='<u2')

    @lru_cache(8)
    def page(p):
        a,n,size=sheet['pages'][p]
        raw=brotli.decompress(buf[a:a+n])
        assert len(raw)==size
        return raw

    def decode(i):
        p,start,w,h=index[i]
        raw=page(p)
        n=w*h
        if raw[start]==0:
            return np.frombuffer(raw,np.uint8,4*n,start+1).reshape(h,w,4)
        assert raw[start]==1
        ids=np.frombuffer(raw,np.uint8,n,start+1)
        codes=palette[ids]
        rare=ids==255
        codes[rare]=np.frombuffer(raw,'<u2',int(rare.sum()),start+1+2*n)
        rgba=np.empty((n,4),np.uint8)
        for channel in range(3):
            rgba[:,channel]=((codes>>(5*channel))&31)*8+4
        rgba[:,3]=np.frombuffer(raw,np.uint8,n,start+1+n)
        return rgba.reshape(h,w,4)
    return decode
