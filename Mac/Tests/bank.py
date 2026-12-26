"""Independent reader for the build-time RGBA and compact release formats."""
import json
import zlib
from functools import lru_cache

import numpy as np


def classic(folder):
    """Resolve only the fixed costume layout. Headers carry no path data."""
    folder=folder.absolute()
    if folder.parts[-4:] in (('Characters','dali','Skins','night'),
                            ('Characters','xiaoman','Skins','night')):
        return folder.with_name('classic')
    if folder.name=='night' and folder.parent.name in ('Events','Hatch','Show'):
        return folder.with_name('dali')
    base=folder.parent if folder.name=='Pickup' else folder
    if base.parent.name=='Toys':
        role=base
    elif base.parent.parent.name=='Moments' and base.name in ('type','cinema','heat','cell','coffee'):
        role=base.parent
    elif base.parent.parent.name=='Lantern' and base.name in ('catch' if base.parent.name=='night' else 'send','reply'):
        role=base.parent
    elif base.parent.parent.name=='Visits' and base.name in ('send','catch','reply') and base.parent.name=='night':
        role=base.parent
    else:
        raise ValueError(f'Unexpected paired bank: {folder}')
    owner={'night':'dali','star':'xiaoman'}[role.name]
    return role.with_name(owner)/folder.relative_to(role)


def reader(folder):
    index=json.loads((folder/'index.json').read_bytes())
    header=folder/'pages.json'
    if not header.exists():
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
    assert (version,len(sheet['palette'])) in ((1,255),(2,2294),(3,8414))
    assert all(0<=value<32768 for value in sheet['palette'])
    palette=np.array(sheet['palette']+[0],dtype='<u2')
    lane=sheet['lane'] if version==3 else 0
    assert lane in (0,1)
    source=classic(folder) if lane else folder
    buf=(source/'poses.bin').read_bytes()

    @lru_cache(8)
    def page(p):
        a,n,size=sheet['pages'][p]
        raw=brotli.decompress(buf[a:a+n])
        assert len(raw)==size
        return raw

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
        raw=page(p)
        n=w*h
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
