"""Build seekable, lossless sprite banks. Only poses on screen need RGBA storage."""
from pathlib import Path
import hashlib, json, sys, zlib
import numpy as np

res=Path(__file__).resolve().parent/'Generated'

def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(',',':')))

class Bank:
    def __init__(self,folder):
        folder.mkdir(parents=True,exist_ok=True)
        self.folder=folder
        self.out=(folder/'poses.bin').open('wb')
        self.blocks=[]
        self.saved={}

    def add(self,im,hit=False):
        assert im.mode=='RGBA'
        raw=im.tobytes()
        key=(im.size,hashlib.sha256(raw).digest())
        if key in self.saved: return self.saved[key]
        n=self.saved[key]=len(self.blocks)
        offset=self.out.tell()
        # Apple's COMPRESSION_ZLIB uses the raw DEFLATE bitstream.
        zip=zlib.compressobj(level=2,wbits=-15)
        self.out.write(zip.compress(raw)+zip.flush())
        size=self.out.tell()-offset
        if hit:
            alpha=np.asarray(im.getchannel('A'))
            self.out.write(np.packbits(alpha>=16,bitorder='little').tobytes())
        self.blocks.append([offset,size,*im.size])
        return n

    def close(self):
        self.out.close()
        dump(self.folder/'index.json',self.blocks)
        print(self.folder.name,len(self.blocks),'unique sprites',flush=True)

def show(who):
    import identities
    ident='dali' if who in ['props','night'] else who
    identities.install(ident)
    import ink,night
    if who=='night': night.night_shift()
    import cards,carry
    folder=res/'Show'/who
    bank=Bank(folder)
    tracks={}
    def track(name,src,count):
        frames=tracks[name]=[]
        for i in range(count):
            items=[]
            for key,(im,left,top,z) in src.layers(ident if who!='props' else who,name,i).items():
                rect=im.getbbox()
                if not rect:continue
                x=round(left*2)+rect[0]
                y=round(top*2)+rect[1]
                tile=im.crop(rect)
                assert x>=0 and x+tile.width<=612 and y>=-200 and y+tile.height<=204,(who,name,i,key,x,y,tile.size)
                items.append(dict(name=key,id=bank.add(tile,True),x=x,y=y,z=z))
            frames.append(items)
    for name,count in dict(open=32,deal=180,caught=156,work=120,peek=44,resume=48,close=32).items():
        track(name,cards,count)
    if who=='aliu':
        for name,count in dict(yawn=121,tea=45,wait=72,ride=169).items():
            track(name,carry,count)
        dump(folder/'height.json',[int(carry.rise(i)) for i in range(169)])
    if who in ('laojiao','dali','night'): track('brace',carry,169)
    if who=='laojiao': track('watch',carry,115)
    bank.close()
    dump(folder/'tracks.json',tracks)

if __name__=='__main__':
    for who in sys.argv[1:]: show(who)
